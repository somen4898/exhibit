"""Dense retrieval: embed every chunk once, cache the vectors, search by exact cosine similarity."""

import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

# Prefixes and input limits are from the model cards. Both models ship with
# empty default prompts, so nothing is added unless it is passed explicitly.
MODELS = {
    "BAAI/bge-small-en-v1.5": {
        "query_prefix": "Represent this sentence for searching relevant passages: ",
        "document_prefix": "",
        "max_tokens": 512,
    },
    "freelawproject/modernbert-embed-base_finetune_512": {
        "query_prefix": "search_query: ",
        "document_prefix": "search_document: ",
        "max_tokens": 8192,
    },
}


class _SentenceTransformerEmbedder:
    def __init__(self, model, device):
        if model not in MODELS:
            raise ValueError(f"unknown embedding model {model!r}; known: {', '.join(MODELS)}")
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as error:
            raise RuntimeError(
                "dense retrieval needs sentence-transformers, which is not installed: run `uv sync --extra dense`"
            ) from error
        vars(self).update(MODELS[model])
        self._model = SentenceTransformer(model, device=device)
        self._model.max_seq_length = self.max_tokens
        self.device = str(self._model.device)

    def count_tokens(self, texts, prefix):
        return [len(ids) for ids in self._model.tokenizer([prefix + text for text in texts])["input_ids"]]

    def embed(self, texts, prefix):
        return self._model.encode(texts, prompt=prefix or None, batch_size=32, show_progress_bar=len(texts) > 1000)


def load_embedder(model, device=None):
    """Load one of MODELS. `device` None is sentence-transformers' choice: MPS on Apple Silicon, else CPU.

    An embedder has `query_prefix`, `document_prefix`, `max_tokens`, `device`,
    `embed(texts, prefix) -> one vector per text` and `count_tokens(texts, prefix)`.
    """
    return _SentenceTransformerEmbedder(model, device)


def cache_key(config, corpus, embedder):
    """Identify the chunk vectors: the corpus, and everything in the config and the embedder that changes them."""
    # The same per-opinion sha256 a corpus manifest records, taken from the
    # loaded texts so a corpus without a manifest has a key too.
    opinions = hashlib.sha256()
    for opinion_id in sorted(corpus):
        opinions.update(opinion_id.encode() + b"\0" + hashlib.sha256(corpus[opinion_id].encode()).digest())
    recipe = {
        "corpus": opinions.hexdigest(),
        "chunk_size": config.chunk_size,
        "chunk_overlap": config.chunk_overlap,
        "embedding_model": config.embedding_model,
        "query_prefix": embedder.query_prefix,
        "document_prefix": embedder.document_prefix,
        "max_tokens": embedder.max_tokens,
        "device": embedder.device,
    }
    return hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()[:16]


def _unit(vectors):
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def dense_search(config, corpus, chunks, embedder, cache_dir):
    """Return (search(query, k) -> ranked chunk indexes, report on the embeddings)."""
    key = cache_key(config, corpus, embedder)
    path = Path(cache_dir) / f"{key}.npz"
    if path.exists():
        with np.load(path) as cached:
            vectors, over_limit = cached["vectors"], int(cached["over_limit"])
            # None for a cache written before build times were stored.
            build_seconds = float(cached["build_seconds"]) if "build_seconds" in cached else None
        print(f"embeddings: reused {path}", file=sys.stderr)
    else:
        started = time.perf_counter()
        texts = [chunk.text for chunk in chunks]
        token_counts = embedder.count_tokens(texts, embedder.document_prefix)
        over_limit = sum(count > embedder.max_tokens for count in token_counts)
        vectors = _unit(embedder.embed(texts, embedder.document_prefix))
        path.parent.mkdir(parents=True, exist_ok=True)
        # Written under another name first, so a build that is killed leaves no half-written cache.
        partial = path.with_suffix(".partial.npz")
        build_seconds = time.perf_counter() - started
        np.savez(partial, vectors=vectors, over_limit=over_limit, build_seconds=build_seconds)
        os.replace(partial, path)
        print(f"embeddings: built {len(texts)} in {build_seconds:.1f} s on {embedder.device}, {path}", file=sys.stderr)

    def search(query, k):
        # One query per call, so a query's vector never depends on which other queries are scored.
        scores = vectors @ _unit(embedder.embed([query], embedder.query_prefix))[0]
        # A stable sort leaves equal scores in chunk id order.
        return np.argsort(-scores, kind="stable")[:k].tolist()

    report = {
        "cache_key": key,
        "device": embedder.device,
        "max_tokens": embedder.max_tokens,
        "chunks": len(chunks),
        "over_limit": over_limit,
        "build_seconds": build_seconds,  # of the run that built the cache; evaluate reports it under "timing"
    }
    return search, report
