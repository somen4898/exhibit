# Reference: commands, formats and caches

The detail the [README](../README.md) leaves out: every command with its flags, the file formats, what the caches are keyed on, and the measurements made along the way. Paths in commands are from the repo root. `DATA` is the data directory that `exhibit fetch` fills (`data` in the README's walk-through). `uv run exhibit <command> --help` lists a command's flags.

The tables under "Dense retrieval" and "Hybrid retrieval and the reranker" were measured on the tuning split of golden set v2, which is the tuning split scored on mined gold spans alone: the "mined gold spans only" column of [`results/tuning-ladder.md`](results/tuning-ladder.md). They are kept as a record of those runs. The current numbers are in [`results/`](results/).

## Setup

Needs [uv](https://docs.astral.sh/uv/), which installs Python 3.13 itself.

```
uv sync --locked                  # what CI installs: no torch
uv sync --locked --extra dense    # adds sentence-transformers and torch, for dense retrieval and the reranker
uv sync --locked --extra answers  # adds the Anthropic SDK, for answer grading (never run)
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

## Dense retrieval

`--retrieval dense` embeds every chunk with a local model and ranks all of them by exact cosine similarity in NumPy: no vector database and no approximate search. Ties are broken by chunk id. It needs `sentence-transformers`, which a plain `uv sync` leaves out because it brings in torch:

```
uv sync --extra dense
uv run exhibit evaluate --corpus DATA/opinions --manifest golden/corpus_manifest.json --golden-set golden/golden_set.jsonl \
    --split tuning --retrieval dense --embedding-model BAAI/bge-small-en-v1.5 --cache-dir DATA/index
```

| Embedding model | Query prefix | Chunk prefix | Input limit |
|---|---|---|---|
| `BAAI/bge-small-en-v1.5` | `Represent this sentence for searching relevant passages: ` | none | 512 tokens |
| `freelawproject/modernbert-embed-base_finetune_512` | `search_query: ` | `search_document: ` | 8,192 tokens |

- **Prefixes**: both models ship with empty default prompts, so the prefixes on their model cards are passed explicitly.
- **Cache**: chunk embeddings are computed once and kept in `--cache-dir` (default `data/index`) as `<key>.npz`. The key is a hash of the corpus (each opinion's id and the sha256 of its stored text, the same checksums the corpus manifest records), chunk size, overlap, embedding model, both prefixes, the input limit and the device. A second run of the same config reuses the file and prints the same bytes.
- **Input limit**: every run prints how many chunks are longer than the model's input limit. Those chunks are truncated to the limit, and the line says so.
- **Device**: `--device cpu` or `mps`; by default MPS on Apple Silicon and CPU elsewhere. Embeddings differ slightly between devices (at most 4e-7 per value for bge-small), so each device has its own cache. For bge-small the top 10 chunks were the same, in the same order, on MPS and CPU for all 66 tuning queries.
- **`--split tuning`** scores only the tuning split. The held-out split is not scored for dense configs until the final table.

Tuning split of golden set v2 (66 queries), chunk size 1000 (56,603 chunks), on an Apple Silicon laptop. One query is 1.5 points of recall here, and these numbers pick no winner:

| Retrieval | recall@10 | MRR@10 | nDCG@10 | Embedding build | Cached run | Cache file | Chunks over the limit |
|---|---|---|---|---|---|---|---|
| keyword | 0.3182 | 0.1308 | 0.1738 | | | | |
| dense, `BAAI/bge-small-en-v1.5` | 0.4545 | 0.1812 | 0.2461 | 297 s on MPS, 1,055 s on CPU | 4 s | 87 MB | 4 of 56,603, truncated |
| dense, `freelawproject/modernbert-embed-base_finetune_512` | 0.5303 | 0.2103 | 0.2863 | 1,418 s on MPS | 4 s | 174 MB | 0 of 56,603 |

## Hybrid retrieval and the reranker

`--retrieval hybrid` fuses the top 100 chunks of keyword search with the top 100 of dense search (`--embedding-model` names the dense half) by reciprocal rank fusion: each ranking gives a chunk 1 / (60 + its rank), and the sums are sorted. Keyword search returns only chunks that share a term with the query, so it can supply fewer than 100. `--reranker BAAI/bge-reranker-v2-m3` works with any retrieval method: the model scores the query against each of the top 50 chunks, and the 10 it scores highest are the results. Ties are broken by chunk id in both. Fusion and the sorting are written by hand; only the model call is a library's.

```
uv run exhibit evaluate --corpus DATA/opinions --manifest golden/corpus_manifest.json --golden-set golden/golden_set.jsonl \
    --split tuning --retrieval hybrid --embedding-model freelawproject/modernbert-embed-base_finetune_512 \
    --reranker BAAI/bge-reranker-v2-m3 --cache-dir DATA/index
```

- **Scores**: the reranker's raw scores are used, not their sigmoid, which rounds the strongest scores to the same 1.0. Inputs are a query and a chunk together, at most 512 tokens, in batches of 16.
- **Cache**: scores are kept in `--cache-dir` as `rerank-<key>.json`, one file per reranker, input limit and device. An entry is one query with the whole list of chunks scored for it, not one query and chunk, because a score moves in its last digits with the other chunks in its batch (up to 1e-6 in a check of 400 pairs). A config therefore gets the same scores whatever other configs have cached, and a second run prints the same bytes. The price is that two configs share an entry only when they retrieve the same 50 chunks in the same order.
- **Input limit**: every run prints how many query and chunk pairs are longer than the reranker's input limit; those are truncated to it, and the line says so.
- **Wiring check**: every run with a reranker prints for how many queries it changed the top 10, and how many queries became hits or stopped being hits.

Tuning split of golden set v2 (66 queries), chunk size 1000, on an Apple Silicon laptop (MPS), with `freelawproject/modernbert-embed-base_finetune_512` as the embedding model. These numbers pick no winner:

| Config | recall@10 | MRR@10 | nDCG@10 | Top 10 changed by the reranker | Became hits | Stopped being hits |
|---|---|---|---|---|---|---|
| hybrid | 0.3939 | 0.2020 | 0.2480 | | | |
| hybrid, reranker | 0.6212 | 0.3462 | 0.4120 | 66 of 66 queries | 16 | 1 |
| dense, reranker | 0.6364 | 0.3480 | 0.4180 | 66 of 66 queries | 10 | 3 |

Scoring 3,300 pairs (66 queries, 50 chunks each) took 328 s the first time, about 10 pairs a second on a machine shared with another job; a cached run of the whole command takes 14 to 20 s. No pair was over the 512-token limit. The cache file is 0.2 MB for the two reranked configs.

## The comparison report

[`docs/results/tuning-ladder.md`](results/tuning-ladder.md) compares the ladder of configs on the tuning split, one change at a time from keyword search. `exhibit report --split held-out` writes the final table, [`docs/results/held-out-ladder.md`](results/held-out-ladder.md): the same ladder on the held-out split, scored once after the recommended config was chosen. The recommended config has held-out recall@10 0.6522 (95% interval [0.5000, 0.7826], 46 queries, mined gold spans only); the configs fall in the same order as on the tuning split, and chunk size 2000 has 0.7391, a difference from it that is within noise. One command writes the whole file from the cached embeddings (`uv sync --extra dense` first):

```
uv run exhibit report --corpus DATA/opinions --cache-dir DATA/index
```

- For every config: recall@10, MRR@10 and nDCG@10 overall and per category, the characters retrieved in the top 10, recall within a fixed budget of 10,000 retrieved characters, median query latency and index build time.
- For every step: the queries gained and lost against the config it is compared with, and a paired bootstrap 95% interval of the difference (10,000 resamples of the queries, seed 0). A step whose interval includes zero reads "within noise: the interval includes zero".
- The budget is filled from the top 100 results of the retrieval method, or from the 50 chunks a reranker re-sorted, in its order.
- A second run changes only the rows of the report's last table, Timing. The first run of a config with a reranker scores its pairs (about 5 s a query on MPS); later runs read the cached scores.
- The ladder is the `LADDER` list in `src/exhibit/report.py`. Only the method with the highest recall@10 at chunk size 1000 (ties by MRR@10) is run at chunk sizes 500 and 2000, and the command refuses a ladder that breaks that rule.

## Error analysis

[`docs/results/error-analysis.md`](results/error-analysis.md) takes the 11 of 66 tuning-split queries that the recommended config (dense retrieval with the FLP model, the reranker, chunk size 1000) fails and gives each one cause: 5 ranking, 3 right opinion but wrong passage, 3 golden-set errors. The facts behind a label are computed; the labels were given by two models in separate passes and are recorded in `golden/error_labels.jsonl`. [`docs/results/error-listing.md`](results/error-listing.md) has every failure with its gold spans and the ten chunks retrieved instead.

```
uv run exhibit error-listing --corpus DATA/opinions --cache-dir DATA/index     # needs --extra dense; writes the listing
uv run exhibit record-error-labels --first FIRST.jsonl --review REVIEW.jsonl --first-reviewer MODEL --reviewer MODEL
uv run exhibit error-analysis --corpus DATA/opinions --cache-dir DATA/index    # writes the analysis from the label record
```

## Answer grading (built, never run)

`exhibit answers` generates an answer to each query from retrieved passages and has a judge mark it on faithfulness and answer relevance. It is tested offline with a fake client and has never been run against the API: the owner decided not to spend the money (about $5 to $7 estimated for the held-out split). The judge is unvalidated and no answer-quality number exists. [`docs/results/answer-grading.md`](results/answer-grading.md) has what was built, the estimate, the commands that would run it and the checks before a first paid call.

```
uv sync --extra answers                                                    # the Anthropic SDK; not in the default install
uv run exhibit answers estimate --corpus DATA/opinions --manifest golden/corpus_manifest.json --split held-out    # a dry run: prints calls, tokens and dollars, makes no call
```

## The baseline and the gate

The baseline (`golden/baseline.json`) is the committed scores of the config CI checks (`ci` in the gate config record `golden/gate_config.json`: keyword search at chunk size 1000) over the whole golden set: the golden set version, the corpus manifest hash, the config, the aggregates, and each query's metrics and the rank of its first relevant chunk. Only this command writes it, and its output is committed in the same pull request as the change that moved the numbers:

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

### The recommended config is gated locally, not in CI

The recommended config (dense retrieval with the FLP model, the reranker, chunk size 1000; see [`docs/results/recommendation.md`](results/recommendation.md)) is too slow for a hosted runner. Measured on one (run [50613736700](https://github.com/somen4898/exhibit/actions/runs/50613736700)): 141.7 s to embed 500 chunks and 76.5 s to score 100 reranker pairs on CPU, which projects to about 345 minutes on a full cache miss and 71 minutes whenever a change to retrieval means every pair is scored again. The limits set beforehand were 90 and 30 minutes. So the required check stays on keyword search, which catches regressions in chunking, the corpus, the golden set, scoring and keyword search, and does not exercise the embedding model or the reranker.

What a failing gate looks like: [pull request #26](https://github.com/somen4898/exhibit/pull/26) is a deliberately bad change to keyword search, left open and unmerged. Its [failing run](https://github.com/somen4898/exhibit/actions/runs/50629963736/job/156226612502) prints "gate FAILED: recall@10 went from 0.4018 to 0.2589 over 112 queries" and the 26 flipped queries with their categories and old and new ranks.

The recommended config (`recommended` in the gate config record) has its own baseline, `golden/baseline-recommended.json`, which records the device it was computed on. Run its gate before merging a change to retrieval; nothing enforces it:

```
uv run exhibit baseline --gate recommended --corpus DATA/opinions --cache-dir DATA/index   # only when the numbers are meant to move
EXHIBIT_CORPUS=DATA/opinions EXHIBIT_CACHE=DATA/index HF_HOME=DATA/hf HF_HUB_OFFLINE=1 uv run --extra dense pytest -m recommended_gate -s
```

## The golden set and the corpus

The golden set is model-reviewed, in three passes. One model drafts a query for each mined candidate, and a different model, in a separate pass, accepts, rewords or rejects it. No person has reviewed the items. The drafter (`claude-fable-5-2`) and the reviewer (`claude-opus-5-5`) are different models of the same family, which is a limitation: they may share blind spots. The one exception is recorded in the README's golden set section: a spot check of 20 items by the repo owner, a non-lawyer, drawn into `docs/spot-check-20.md`. It is not a review of the golden set.

The first review passed 151 of 200 candidates and looked lenient, so the passed items were reviewed twice more by `claude-opus-5-5` with limited context: only the query and the gold span marked in its surrounding text, without the citing sentence, the case, the category or any earlier decision. The second review asked whether the gold span alone answers the query and rejected 81 of 151: 76 as a fragment that does not make sense read alone, 4 as not answered, 1 for repeating the span's wording. A gold span is the words a citing opinion quoted, so it often starts or stops mid-sentence, and it only marks where the answer is. The third review therefore took the 76 fragments and asked whether the complete sentence around the gold span answers the query: it kept 72 and rejected 4. Decoys, each a query paired with another item's gold span, were mixed in unannounced; all 10 in the second review and all 8 in the third were rejected as not answered. The rule: a golden item is kept when the passage at its gold span answers the query; the span may be a fragment of that passage. Golden set v2 is the 120 items of v1 minus the 8 that failed: 112 golden items, 66 tuning and 46 held-out. `golden/README.md` has the details and the limits.

- `golden/review.jsonl`: the decision on every candidate, with the drafted query, the reason for a rejection, and the drafter and reviewer model ids.
- `golden/review2.jsonl` and `golden/review3.jsonl`: the second and third reviews' answers, justification and verdict on every item they covered and on the decoys.
- `golden/categories.json`: the category definitions and each golden item's category.
- `golden/golden_set.jsonl`: the golden items, each with `"version": 3`, the reviews it passed with their model ids, and its `split` (`tuning` or `held-out`). Version 3 is version 2 plus the gold spans added by hole filling (below).
- `golden/hole_review.jsonl`, `golden/hole_confirmation.jsonl` and `golden/relabel.jsonl`: the hole review's verdict on every passage it read, the second verdict on each yes, and the blind re-label.
- `golden/word_overlap.txt`: the output of `exhibit overlap` for this golden set and corpus.
- `golden/corpus_manifest.json`: the 1,000 opinions of the corpus with a sha256 each. `exhibit.evaluate.manifest_hash` gives the hash that identifies the corpus.

`DATA` is the data directory that `exhibit fetch` fills. The first two commands are how the candidates were mined; they download every opinion that F.3d volumes 800 to 803 cite, far more than the corpus, and are not needed to reproduce the results. `exhibit mine` is offline and seeded, and its printed funnel is committed as `golden/mining_funnel.txt`.

```
uv run exhibit fetch --data-dir DATA --volumes 800 803                        # everything mining needs; one request at a time, cached, checksums verified
uv run exhibit mine --data-dir DATA --volumes 800 803 > golden/mining_funnel.txt   # writes golden/candidates.jsonl and prints the funnel
uv run exhibit review-sheet --corpus DATA/opinions --drafts DRAFTS.jsonl      # what the reviewer reads
uv run exhibit record-review --drafts DRAFTS.jsonl --decisions DECISIONS.jsonl --drafter MODEL --reviewer MODEL
uv run exhibit second-review-sheet --corpus DATA/opinions --sheet 1           # what the second reviewer reads, sheet 1 of 7
uv run exhibit record-second-review --answers ANSWERS.jsonl --reviewer MODEL  # both commands take --third for the third review
uv run exhibit golden-set                                                     # the three review records + categories -> golden set, with the split
uv run exhibit corpus-manifest --data-dir DATA                                # cited opinions of the first review's golden items + seeded distractors
uv run exhibit fetch --data-dir DATA --manifest golden/corpus_manifest.json   # download and verify exactly the corpus
uv run exhibit overlap --corpus DATA/opinions --manifest golden/corpus_manifest.json
uv run exhibit evaluate --corpus DATA/opinions --manifest golden/corpus_manifest.json --golden-set golden/golden_set.jsonl
uv run exhibit spot-check --corpus DATA/opinions > docs/spot-check-20.md       # 20 random golden items for an optional check
```

- **Split**: drawn for v1, random within each category, 60% tuning and 40% held-out, seed 0. Items that passed the later reviews have the split they had in v1, so categories are no longer exactly 60/40. `golden-set` always gives the same file, and a test checks the committed one against it.
- **Word overlap**: the share of a query's distinct terms (stopwords removed, the rest stemmed, as keyword search sees them) that also occur in its mined gold span. `overlap` prints it for each golden item, the median, and the low-overlap and high-overlap halves.
- **Corpus**: the cited opinions of the golden items plus distractors drawn with seed 0 from the other cited opinions mining located. No citing opinion is in it.
- **Checking the manifest**: `EXHIBIT_DATA=DATA uv run pytest -m data` checks that `exhibit corpus-manifest` still gives the committed manifest. It needs the whole mining download, not only the corpus.

## Hole filling and golden set v3

A hole is a passage that answers a query but is not recorded as a gold span, so a config that retrieves it is scored as a miss. For the 55 of 66 tuning queries that at least one of the ladder's eight configs missed, the top 10 results of all eight were pooled into 1,209 passages (1.8 million characters), and `claude-opus-5-5` read each with only the query beside it. It said 91 answer their query and quoted the sentences that do (3 quotes were over the 500-character limit); 15 of 15 hidden positive controls were answered yes and 15 of 15 negative controls no. Because those controls were easy, a second pass judged every yes again on the quoted text alone and confirmed 81 of 91, with 20 of 20 hard negative controls (on-subject sentences from passages the first pass rejected) answered no and 10 of 10 positive controls answered yes. Only confirmed holes are kept: 78 extra gold spans on 32 tuning queries. 5 tuning queries now have 5 or more gold spans, which marks them as generic questions. `golden/README.md` has the method, the record format and the limits.

- **Tuning split only.** The held-out split is still scored on mined gold spans alone, so tuning numbers are no longer comparable with held-out numbers at the same strictness. `docs/results/tuning-ladder.md` scores every config both ways. The tuning tables above are on golden set v2, which is the mined spans alone.
- **The baseline moved with the golden set, not the search**: keyword recall@10 over the 112 queries is 0.2679 on v2 and 0.4018 on v3. With the old baseline the gate fails with "The baseline cannot be compared with this run", until `exhibit baseline` is run and committed.
- **Blind re-label**: the same reviewer model judged 20 earlier items again without seeing its first verdict and agreed with itself on 17 of 20 ([`docs/results/self-agreement.md`](results/self-agreement.md)). That is a model's agreement with itself, not with a person.

```
uv run exhibit hole-listing --corpus DATA/opinions --cache-dir DATA/index --out LISTING.jsonl   # needs --extra dense
uv run exhibit hole-sheet --corpus DATA/opinions --sheet 1                                      # what the reviewer reads, sheet 1 of 42
uv run exhibit record-holes --corpus DATA/opinions --listing LISTING.jsonl --answers ANSWERS.jsonl --reviewer MODEL
uv run exhibit confirmation-sheet --corpus DATA/opinions --sheet 1                              # the confirmation of each yes, sheet 1 of 5
uv run exhibit record-confirmation --corpus DATA/opinions --answers ANSWERS.jsonl --reviewer MODEL
uv run exhibit golden-set                                                                       # golden set v3: confirmed holes only
uv run exhibit relabel-sheet --corpus DATA/opinions --sheet 1                                   # the blind re-label, sheet 1 of 2
uv run exhibit record-relabel --answers ANSWERS.jsonl --reviewer MODEL
```
