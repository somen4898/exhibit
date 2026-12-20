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

## The baseline and the gate

The baseline (`golden/baseline.json`) is the committed scores of the gate config (`golden/gate_config.json`, keyword search at chunk size 1000 for now) over the whole golden set: the golden set version, the corpus manifest hash, the config, the aggregates, and each query's metrics and the rank of its first relevant chunk. Only this command writes it, and its output is committed in the same pull request as the change that moved the numbers:

```
uv run exhibit baseline --corpus DATA/opinions
```

The gate is one test that evaluates the gate config on the real corpus and compares it with the baseline. It is left out of the ordinary `uv run pytest` and fails, not skips, when the corpus is missing:

```
EXHIBIT_CORPUS=DATA/opinions uv run pytest -m gate
```

- It fails when recall@10 is more than 0.01 below the baseline (a drop of exactly 0.01 passes; hits are counted as whole numbers, so rounding cannot move the line), and prints every query that went from hit to miss or back, with its category and the old and new rank.
- It fails with a separate message, without comparing, when the golden set version or the corpus manifest hash differs from the baseline's.
- It is a tripwire for regressions, not evidence that one config is better than another.
- `.github/workflows/gate.yml` runs the tests and then the gate on every pull request. The corpus is kept in the Actions cache under the hash of the corpus manifest and downloaded again when that changes; nothing else uses the network, and no paid API is called. The check to require is `gate`, which fails if the gate was skipped or did not finish.

## Golden set v1 and the corpus

The golden set is model-reviewed: one model drafts a query for each mined candidate, and a different model, in a separate pass, accepts, rewords or rejects it. No person has checked the items. The drafter (`claude-fable-5-2`) and the reviewer (`claude-opus-5-5`) are different models of the same family, which is a limitation: they may share blind spots. `docs/spot-check-20.md` is an optional check of 20 random items that has not been done.

- `golden/review.jsonl`: the decision on every candidate, with the drafted query, the reason for a rejection, and the drafter and reviewer model ids.
- `golden/categories.json`: the category definitions and each golden item's category.
- `golden/golden_set.jsonl`: the golden items, each with `"version": 1` and its `split` (`tuning` or `held-out`).
- `golden/word_overlap.txt`: the output of `exhibit overlap` for this golden set and corpus.
- `golden/corpus_manifest.json`: the 1,000 opinions of the corpus with a sha256 each. `exhibit.evaluate.manifest_hash` gives the hash that identifies the corpus.

`DATA` is the data directory that `exhibit fetch` fills.

```
uv run exhibit review-sheet --corpus DATA/opinions --drafts DRAFTS.jsonl      # what the reviewer reads
uv run exhibit record-review --drafts DRAFTS.jsonl --decisions DECISIONS.jsonl --drafter MODEL --reviewer MODEL
uv run exhibit golden-set                                                     # review record + categories -> golden set, with the split
uv run exhibit corpus-manifest --data-dir DATA                                # cited opinions + seeded distractors
uv run exhibit fetch --data-dir DATA --manifest golden/corpus_manifest.json   # download and verify exactly the corpus
uv run exhibit overlap --corpus DATA/opinions --manifest golden/corpus_manifest.json
uv run exhibit evaluate --corpus DATA/opinions --manifest golden/corpus_manifest.json --golden-set golden/golden_set.jsonl
uv run exhibit spot-check --corpus DATA/opinions > docs/spot-check-20.md       # 20 random golden items for an optional check
```

- **Split**: random within each category, 60% tuning and 40% held-out, seed 0. `golden-set` always gives the same file, and a test checks the committed one against it.
- **Word overlap**: the share of a query's distinct terms (stopwords removed, the rest stemmed, as keyword search sees them) that also occur in its gold span. `overlap` prints it for each golden item, the median, and the low-overlap and high-overlap halves.
- **Corpus**: the cited opinions of the golden items plus distractors drawn with seed 0 from the other cited opinions mining located. No citing opinion is in it.
