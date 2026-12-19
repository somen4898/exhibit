# Exhibit

A retrieval evaluation harness for a legal research assistant: a golden set, retrieval metrics, and a gate that fails a pull request when recall@10 regresses.

## Setup

Needs [uv](https://docs.astral.sh/uv/), which installs Python 3.13 itself.

```
uv sync
uv run pytest
```

## Evaluate a config

Score a config against a golden set. The fixture corpus is four short fictional opinions:

```
uv run exhibit evaluate --corpus tests/fixtures/corpus --golden-set tests/fixtures/golden_set.jsonl --chunk-size 200
```

It prints recall@10, MRR@10 and nDCG@10 for each query and over all queries. `--retrieval oracle` is the oracle run (fed the gold spans, scores 1.0) and `--retrieval null` is the null run (returns nothing, scores 0.0).

- **Corpus**: a directory with one `<opinion id>.txt` file per opinion.
- **Golden set**: one golden item per line, as JSON with `id`, `query`, `category` and `gold_spans` (each an `opinion_id`, `start` and `end` in characters).
- **Chunks**: fixed character windows with 15% overlap.
- **Keyword search**: BM25 (`bm25s`, Lucene variant, k1 = 1.5, b = 0.75) with English stopwords removed and Snowball stemming. Ties are broken by chunk id.
- **Relevance**: a chunk is relevant if it contains at least half of the characters of any of the query's gold spans.
- **Scoring**: a query's gold spans are alternatives, so one relevant chunk in the top 10 is enough. recall@10 is 1 or 0, MRR@10 is 1 / rank of the first relevant chunk, and nDCG@10 is 1 / log2(rank + 1) of that same chunk.
