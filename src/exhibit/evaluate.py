import hashlib
import json
import sys
import time
from dataclasses import asdict, dataclass
from math import log2
from pathlib import Path
from statistics import fmean, median
from typing import NamedTuple

from exhibit.dense import dense_search, load_embedder
from exhibit.keyword import keyword_search
from exhibit.rerank import cached_reranker, load_reranker

K = 10
METRICS = ("recall@10", "mrr@10", "ndcg@10")
BUDGET = 10_000  # characters of retrieved text that "recall@budget" allows a query
# shortcut: the budget is filled from the top 100 results only, enough while chunks average over
# 100 characters; fetch deeper if a chunk size under 100 is ever compared.
DEPTH = 100
RETRIEVAL_METHODS = ("keyword", "dense", "hybrid", "oracle", "null")
FUSION_DEPTH = 100  # hybrid fuses this many results from each of keyword and dense search
FUSION_K = 60  # the constant of reciprocal rank fusion
RERANK_DEPTH = 50  # a reranker re-sorts this many results


@dataclass(frozen=True)
class Config:
    chunk_size: int
    retrieval: str  # one of RETRIEVAL_METHODS
    chunk_overlap: float = 0.15
    embedding_model: str | None = None  # dense and hybrid retrieval only: one of exhibit.dense.MODELS
    reranker: str | None = None  # one of exhibit.rerank.RERANKERS; re-sorts the top RERANK_DEPTH results


class Chunk(NamedTuple):
    opinion_id: str
    start: int
    end: int
    text: str


def load_corpus(directory, manifest=None):
    """Read a directory of <opinion id>.txt files into {opinion id: stored text}.

    With `manifest`, the path of a corpus manifest, read only the opinions it lists.
    """
    directory = Path(directory)
    if manifest is None:
        paths = sorted(directory.glob("*.txt"))
    else:
        paths = [directory / f"{opinion_id}.txt" for opinion_id in sorted(json.loads(Path(manifest).read_text()))]
    # Bytes, not read_text: newline translation would shift every offset.
    return {path.stem: path.read_bytes().decode("utf-8") for path in paths}


def manifest_hash(manifest):
    """The sha256 of a corpus manifest file: what identifies the corpus a baseline was scored on."""
    return hashlib.sha256(Path(manifest).read_bytes()).hexdigest()


def load_golden_set(path):
    """Read golden items, one JSON object per line."""
    with open(path, encoding="utf-8") as lines:
        return [json.loads(line) for line in lines if line.strip()]


def chunk_corpus(corpus, size, overlap):
    """Cut every opinion into fixed character windows, in chunk id order."""
    step = size - round(size * overlap)
    if step < 1:
        raise ValueError(f"chunk size {size} with overlap {overlap} never advances")
    chunks = []
    for opinion_id in sorted(corpus):
        text = corpus[opinion_id]
        for start in range(0, len(text), step):
            end = min(start + size, len(text))
            chunks.append(Chunk(opinion_id, start, end, text[start:end]))
            if end == len(text):
                break
    return chunks


def is_relevant(chunk, gold_spans):
    """A chunk is relevant if it contains at least half of any gold span."""
    for span in gold_spans:
        if span["opinion_id"] == chunk.opinion_id:
            shared = min(chunk.end, span["end"]) - max(chunk.start, span["start"])
            if 2 * shared >= span["end"] - span["start"]:
                return True
    return False


def score(relevant_flags):
    """Metrics for one query from the relevance of its ranked results."""
    if True not in relevant_flags:
        return dict.fromkeys(METRICS, 0.0)
    # Gold spans are alternatives, so the ideal ranking is one relevant chunk
    # at rank 1 and only the first relevant result counts towards nDCG.
    rank = relevant_flags.index(True) + 1
    return {"recall@10": 1.0, "mrr@10": 1 / rank, "ndcg@10": 1 / log2(rank + 1)}


def fuse(rankings):
    """Reciprocal rank fusion: each ranking gives an item 1 / (FUSION_K + its rank); ties go to the lower item."""
    scores = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1 / (FUSION_K + rank)
    return sorted(scores, key=lambda item: (-scores[item], item))


def within_budget(chunks):
    """How many of the ranked chunks are read before the next would pass BUDGET characters.

    Each chunk counts its full length, so text that two overlapping chunks share counts twice.
    """
    total = 0
    for count, chunk in enumerate(chunks):
        total += len(chunk.text)
        if total > BUDGET:
            return count
    return len(chunks)


def aggregate(queries):
    """The mean of each per-query figure over `queries`."""
    return {
        "queries": len(queries),
        **{key: fmean(query[key] for query in queries) for key in (*METRICS, "characters@10", "recall@budget")},
    }


def _first_rerank_seconds(config, rerank_report, work):
    """The reranker's scoring time on the run that scored every pair of this config, kept beside its scores.

    None when no such run was recorded: a cached run is a lookup and says nothing about the reranker's cost.
    """
    path = work["path"].with_suffix(".seconds.json")
    recorded = json.loads(path.read_text()) if path.exists() else {}
    run = json.dumps([asdict(config), rerank_report["pairs"]], sort_keys=True)
    if work["scored"] == rerank_report["pairs"] > 0:
        recorded[run] = work["seconds"]
        path.write_text(json.dumps(recorded, indent=1))
    return recorded.get(run)


def evaluate(config, golden_set, corpus, embedder=None, cache_dir="data/index", reranker=None):
    """Score a config against a golden set; return per-query results and aggregates.

    A dense or hybrid config keeps its chunk embeddings in `cache_dir`, and a
    config with a reranker keeps its scores there. Models are loaded unless an
    `embedder` or a `reranker` is passed. Everything in the result is the same
    on every run except `timing`, which is measured.
    """
    if not golden_set:
        raise ValueError("the golden set is empty")
    for item in golden_set:
        for span in item["gold_spans"]:
            text = corpus.get(span["opinion_id"], "")
            if not 0 <= span["start"] < span["end"] <= len(text):
                raise ValueError(f"golden item {item['id']}: gold span {span} is not in the corpus")

    dense_report = keyword_seconds = embedding_seconds = None
    # Enough results to fill the budget. A reranker re-sorts RERANK_DEPTH results, and the budget is filled from those.
    depth = RERANK_DEPTH if config.reranker else DEPTH
    # search(golden item) -> ranked chunks
    if config.retrieval == "oracle":  # fed the gold spans themselves; must score 1.0
        def search(item):
            spans = [(s["opinion_id"], s["start"], s["end"]) for s in item["gold_spans"][:K]]
            return [Chunk(o, start, end, corpus[o][start:end]) for o, start, end in spans]
    else:
        chunks = chunk_corpus(corpus, config.chunk_size, config.chunk_overlap)
        if config.retrieval in ("keyword", "hybrid"):
            started = time.perf_counter()
            bm25 = keyword_search([chunk.text for chunk in chunks])
            keyword_seconds = time.perf_counter() - started
        if config.retrieval in ("dense", "hybrid"):
            embedder = embedder or load_embedder(config.embedding_model)
            nearest, dense_report = dense_search(config, corpus, chunks, embedder, cache_dir)
            embedding_seconds = dense_report.pop("build_seconds")
        if config.retrieval == "keyword":
            search = lambda item: [chunks[i] for i in bm25(item["query"], depth)]
        elif config.retrieval == "dense":
            search = lambda item: [chunks[i] for i in nearest(item["query"], depth)]
        elif config.retrieval == "hybrid":
            # Chunks are in chunk id order, so the lower index is the lower chunk id.
            search = lambda item: [
                chunks[i]
                for i in fuse([bm25(item["query"], FUSION_DEPTH), nearest(item["query"], FUSION_DEPTH)])[:depth]
            ]
        elif config.retrieval == "null":  # returns nothing; must score 0.0
            search = lambda item: []
        else:
            raise ValueError(f"unknown retrieval method: {config.retrieval!r}")

    rerank_report = None
    if config.reranker:
        rerank, rerank_report, rerank_work = cached_reranker(
            config, reranker or load_reranker(config.reranker), cache_dir)
        rerank_report.update(reordered=0, hits_gained=0, hits_lost=0)

    queries, seconds = [], []
    for item in golden_set:
        started = time.perf_counter()
        ranked = search(item)
        seconds.append(time.perf_counter() - started)
        if config.reranker:
            before = ranked[:K]
            ranked = rerank(item["query"], ranked)
            # The wiring check: how often reranking changed the top results, and whether the query is a hit.
            was_hit, is_hit = (any(is_relevant(chunk, item["gold_spans"]) for chunk in top) for top in (before, ranked[:K]))
            rerank_report["reordered"] += ranked[:K] != before
            rerank_report["hits_gained"] += is_hit and not was_hit
            rerank_report["hits_lost"] += was_hit and not is_hit
        flags = [is_relevant(chunk, item["gold_spans"]) for chunk in ranked]
        budget_flags = flags[: within_budget(ranked)]
        ranked, flags = ranked[:K], flags[:K]
        queries.append(
            {
                "id": item["id"],
                "category": item["category"],
                **score(flags),
                "characters@10": sum(len(chunk.text) for chunk in ranked),
                "recall@budget": float(True in budget_flags),
                "results": [
                    {
                        "chunk_id": f"{chunk.opinion_id}:{chunk.start}-{chunk.end}",
                        **chunk._asdict(),
                        "relevant": flag,
                    }
                    for chunk, flag in zip(ranked, flags)
                ],
            }
        )
    # A field that does not apply to the config (None) is left out.
    result = {
        "config": {key: value for key, value in asdict(config).items() if value is not None},
        "aggregates": aggregate(queries),
        "categories": {
            category: aggregate([query for query in queries if query["category"] == category])
            for category in sorted({query["category"] for query in queries})
        },
        "queries": queries,
    }
    if dense_report:
        result["dense"] = dense_report
    # Measured, so not the same on every run: the build time of the keyword index, the build time of the
    # embeddings as recorded when they were cached (None when it was not), and the median time of one search.
    result["timing"] = {
        "keyword_build_seconds": keyword_seconds,
        "embedding_build_seconds": embedding_seconds,
        "median_query_seconds": median(seconds),
    }
    if rerank_report:
        result["rerank"] = rerank_report
        print(f"reranker: scored {rerank_work['scored']} pairs in {rerank_work['seconds']:.1f} s on"
              f" {rerank_report['device']}, reused {rerank_report['pairs'] - rerank_work['scored']},"
              f" {rerank_work['path']}", file=sys.stderr)
        result["timing"]["rerank_seconds"] = _first_rerank_seconds(config, rerank_report, rerank_work)
    return result
