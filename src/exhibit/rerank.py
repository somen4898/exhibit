"""Reranking: a cross-encoder scores each query and chunk together; every score is cached on disk."""

import hashlib
import json
import os
import time
from pathlib import Path

# The input limit is the max_length the model card's examples use.
RERANKERS = {"BAAI/bge-reranker-v2-m3": {"max_tokens": 512}}


class _CrossEncoderReranker:
    def __init__(self, model, device):
        if model not in RERANKERS:
            raise ValueError(f"unknown reranker {model!r}; known: {', '.join(RERANKERS)}")
        try:
            from sentence_transformers import CrossEncoder
            from torch import nn
        except ImportError as error:
            raise RuntimeError(
                "reranking needs sentence-transformers, which is not installed: run `uv sync --extra dense`"
            ) from error
        vars(self).update(RERANKERS[model])
        # Raw scores, not the default sigmoid, which rounds the strongest scores to the same 1.0.
        self._model = CrossEncoder(model, device=device, max_length=self.max_tokens, activation_fn=nn.Identity())
        self.device = str(self._model.device)

    def count_tokens(self, query, texts):
        return [len(ids) for ids in self._model.tokenizer([query] * len(texts), texts)["input_ids"]]

    def score(self, query, texts):
        return self._model.predict([(query, text) for text in texts], batch_size=16).tolist()


def load_reranker(model, device=None):
    """Load one of RERANKERS. `device` None is sentence-transformers' choice: MPS on Apple Silicon, else CPU.

    A reranker has `max_tokens`, `device`, `score(query, texts) -> one number per text`
    and `count_tokens(query, texts) -> the length of each query and text together`.
    """
    return _CrossEncoderReranker(model, device)


def cached_reranker(config, reranker, cache_dir):
    """Return (rerank(query, chunks) -> the chunks best first, report on the pairs, work done this run).

    One file holds the scores of one reranker, input limit and device. An entry
    is one query with the whole list of chunks scored for it, because a score
    moves in its last digits with the other chunks in its batch: a config then
    gets the same scores whatever other configs have cached.
    """
    recipe = {"reranker": config.reranker, "max_tokens": reranker.max_tokens, "device": reranker.device}
    key = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()[:16]
    path = Path(cache_dir) / f"rerank-{key}.json"
    # {sha256 of the query and its chunk texts: [[score, whether the pair is over the input limit] per chunk]}
    cached = json.loads(path.read_text()) if path.exists() else {}
    report = {
        "cache_key": key,
        "device": reranker.device,
        "max_tokens": reranker.max_tokens,
        "pairs": 0,
        "over_limit": 0,
    }
    work = {"path": path, "scored": 0, "seconds": 0.0}

    def rerank(query, chunks):
        texts = [chunk.text for chunk in chunks]
        entry = hashlib.sha256(json.dumps([query, *texts]).encode()).hexdigest()
        if entry not in cached and texts:
            started = time.perf_counter()
            token_counts = reranker.count_tokens(query, texts)
            cached[entry] = [
                [score, tokens > reranker.max_tokens] for score, tokens in zip(reranker.score(query, texts), token_counts)
            ]
            path.parent.mkdir(parents=True, exist_ok=True)
            # Written after every query, under another name first, so a run that is killed keeps what it scored.
            partial = path.with_suffix(".partial")
            partial.write_text(json.dumps(cached))
            os.replace(partial, path)
            work["scored"] += len(texts)
            work["seconds"] += time.perf_counter() - started
        scores = cached.get(entry, [])
        report["pairs"] += len(texts)
        report["over_limit"] += sum(over for _, over in scores)
        # Best score first; equal scores in chunk id order.
        order = sorted(range(len(chunks)), key=lambda i: (-scores[i][0], chunks[i].opinion_id, chunks[i].start))
        return [chunks[i] for i in order]

    return rerank, report, work
