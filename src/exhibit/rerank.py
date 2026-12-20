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

    One file holds the scores of one reranker, input limit and device, keyed
    by the sha256 of the query and the chunk text.
    """
    recipe = {"reranker": config.reranker, "max_tokens": reranker.max_tokens, "device": reranker.device}
    key = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()[:16]
    path = Path(cache_dir) / f"rerank-{key}.json"
    # {pair: [score, whether the pair is over the input limit]}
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
        pairs = [hashlib.sha256(f"{query}\0{chunk.text}".encode()).hexdigest() for chunk in chunks]
        new = [chunk.text for pair, chunk in zip(pairs, chunks) if pair not in cached]
        if new:
            started = time.perf_counter()
            scores, token_counts = reranker.score(query, new), reranker.count_tokens(query, new)
            for text, score, tokens in zip(new, scores, token_counts):
                cached[hashlib.sha256(f"{query}\0{text}".encode()).hexdigest()] = [score, tokens > reranker.max_tokens]
            path.parent.mkdir(parents=True, exist_ok=True)
            # Written after every query, under another name first, so a run that is killed keeps what it scored.
            partial = path.with_suffix(".partial")
            partial.write_text(json.dumps(cached))
            os.replace(partial, path)
            work["scored"] += len(new)
            work["seconds"] += time.perf_counter() - started
        report["pairs"] += len(pairs)
        report["over_limit"] += sum(cached[pair][1] for pair in pairs)
        scored = zip(pairs, chunks)
        return [chunk for _, chunk in sorted(scored, key=lambda p: (-cached[p[0]][0], p[1].opinion_id, p[1].start))]

    return rerank, report, work
