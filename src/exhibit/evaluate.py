import json
from dataclasses import asdict, dataclass
from math import log2
from pathlib import Path
from statistics import fmean
from typing import NamedTuple

from exhibit.keyword import keyword_search

K = 10
METRICS = ("recall@10", "mrr@10", "ndcg@10")


@dataclass(frozen=True)
class Config:
    chunk_size: int
    retrieval: str  # "keyword"
    chunk_overlap: float = 0.15


class Chunk(NamedTuple):
    opinion_id: str
    start: int
    end: int
    text: str


def load_corpus(directory):
    """Read a directory of <opinion id>.txt files into {opinion id: stored text}."""
    # Bytes, not read_text: newline translation would shift every offset.
    return {
        path.stem: path.read_bytes().decode("utf-8")
        for path in sorted(Path(directory).glob("*.txt"))
    }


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


def score(relevant_flags, relevant_total):
    """Metrics for one query from the relevance of its ranked results."""
    gains = [1 / log2(rank + 1) for rank, hit in enumerate(relevant_flags, 1) if hit]
    if not gains:
        return dict.fromkeys(METRICS, 0.0)
    ideal = sum(1 / log2(rank + 1) for rank in range(1, min(relevant_total, K) + 1))
    return {
        "recall@10": 1.0,
        "mrr@10": 1 / (relevant_flags.index(True) + 1),
        "ndcg@10": sum(gains) / ideal,
    }


def evaluate(config, golden_set, corpus):
    """Score a config against a golden set; return per-query results and aggregates."""
    chunks = chunk_corpus(corpus, config.chunk_size, config.chunk_overlap)
    if config.retrieval == "keyword":
        search = keyword_search([chunk.text for chunk in chunks])
    else:
        raise ValueError(f"unknown retrieval method: {config.retrieval!r}")

    queries = []
    for item in golden_set:
        relevant = [i for i, chunk in enumerate(chunks) if is_relevant(chunk, item["gold_spans"])]
        ranked = search(item["query"], K)
        flags = [i in relevant for i in ranked]
        queries.append(
            {
                "id": item["id"],
                "category": item["category"],
                **score(flags, len(relevant)),
                "results": [
                    {
                        "chunk_id": f"{chunks[i].opinion_id}:{chunks[i].start}-{chunks[i].end}",
                        **chunks[i]._asdict(),
                        "relevant": flag,
                    }
                    for i, flag in zip(ranked, flags)
                ],
            }
        )
    aggregates = {"queries": len(queries)}
    for metric in METRICS:
        aggregates[metric] = fmean(query[metric] for query in queries)
    return {"config": asdict(config), "aggregates": aggregates, "queries": queries}
