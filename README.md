# Exhibit

Exhibit is a retrieval evaluation harness for a legal research assistant. It answers one question: when the search behind the assistant changes, does it still find the passage that answers a lawyer's question?

It has three parts: a golden set of queries with the passages that answer them, retrieval metrics scored against it, and a CI gate that fails a pull request when recall@10 regresses. It does not include the assistant. It scores search configs (a chunk size, keyword, dense or hybrid retrieval, an optional reranker) over a fixed corpus of US court opinions.

<!-- numbers: docs/results/held-out-ladder.md, golden/README.md -->
In short:

- **The golden set** is 112 golden items mined from real citations: where one opinion quotes another word for word, the quoted passage is the answer. It is reviewed by a model, not by a person.
- **The result:** on the 46 held-out queries the recommended config (dense retrieval, a reranker, chunk size 1000) has recall@10 0.6522, with a 95% interval of [0.5000, 0.7826]. Keyword search has 0.1957. The intervals are wide and the numbers are lower bounds; see [Limitations](#limitations).
- **The gate** is a required check on every pull request. [One pull request](https://github.com/somen4898/exhibit/pull/26) is left open to show it failing.
- **Answer grading** has run only on free local models (`qwen3.5:9b` answering, `gemma3:12b` judging), never on the Claude models it was designed for. The local judge did not separate the retrieval methods, so it does not say whether better retrieval gives better answers; see [Answer grading](#answer-grading-run-on-local-models-only).
<!-- /numbers -->

## Architecture

<!-- numbers: golden/README.md, golden/mining_funnel.txt, docs/results/held-out-ladder.md -->
```mermaid
flowchart TD
    CAP["Caselaw Access Project<br/>static.case.law"] -->|"exhibit fetch, checksums verified"| OPS["Opinions"]
    OPS -->|"exhibit mine: verbatim quotes with pin cites"| CAND["200 candidates"]
    CAND -->|"queries drafted by a model, three model reviews,<br/>hole filling on the tuning split"| GS["Golden set v3<br/>112 golden items: 66 tuning, 46 held-out"]
    OPS -->|"cited opinions plus distractors"| CORPUS["Corpus<br/>1,000 opinions, fixed by a manifest"]
    CORPUS --> CHUNK
    subgraph CONFIG["Config"]
        CHUNK["Chunks<br/>size 500, 1000 or 2000"] --> RETRIEVAL["Retrieval<br/>keyword, dense or hybrid"]
        RETRIEVAL --> RERANK["Reranker<br/>optional, re-sorts the top 50"]
    end
    RERANK -->|"ranked chunks per query"| SCORE["Scoring<br/>recall@10, MRR@10, nDCG@10,<br/>recall within 10,000 characters"]
    GS --> SCORE
    SCORE --> REPORT["Comparison report<br/>the ladder of configs, bootstrap intervals"]
    SCORE --> ERRORS["Error analysis<br/>one cause per failure"]
    SCORE --> BASELINE["Baseline<br/>committed scores"]
    BASELINE --> GATE["Gate<br/>required CI check on keyword search,<br/>local check on the recommended config"]
    RERANK -.->|"retrieved chunks"| ANSWERS["Answer grading<br/>generator and judge<br/>run on local models only"]
```
<!-- /numbers -->

- **Corpus** (`src/exhibit/fetch.py`): opinions from the [Caselaw Access Project](https://case.law), downloaded one at a time and checked against the sha256 in `golden/corpus_manifest.json`. The hash of that file identifies the corpus in every result.
- **Golden set** (`mining.py`, `golden.py`, `holes.py`): each golden item is a query, a category (one of seven areas of law) and one or more gold spans, each an opinion id with start and end character positions.
- **Config** (`evaluate.py`, `keyword.py`, `dense.py`, `rerank.py`): chunks are fixed character windows with 15% overlap. Keyword search is BM25. Dense retrieval is exact cosine similarity in NumPy over cached embeddings, with no vector database. Hybrid is reciprocal rank fusion of the two. Fusion, the metrics and the bootstrap are written by hand.
- **Scoring** (`evaluate.py`, `report.py`): a chunk is relevant when it holds at least half of the characters of one of the query's gold spans. A query is a hit when a relevant chunk is in its top 10. Gold spans are alternatives, so one is enough.
- **Gate** (`gate.py`): compares a run with the committed baseline and prints every query that flipped.
- **Answer grading** (`answers.py`): drawn as built. It has run on local models through Ollama (`--local`), never on Claude.

Two runs of one config on one machine print the same bytes. Anything timed goes into a report's last table, Timing, which is the only part that changes between runs.

## How the golden set was built

<!-- numbers: golden/mining_funnel.txt, golden/README.md, golden/word_overlap.txt -->
Nobody wrote the answers. When a court quotes an earlier opinion word for word and gives the page (a pin cite), it has marked a passage that answers a legal question. Exhibit mines those.

1. **Mining.** `exhibit mine` read the 437 courts of appeals opinions in F.3d volumes 800 to 803 and found 5,155 candidates: a quote followed by a citation with a pin cite. 2,148 were located exactly once in the cited opinion, 1,892 of those on the pin-cited page, and 1,457 were clean (not a quote of a third opinion, not quoted by two citing opinions). 344 citing opinions had a clean candidate, and 200 were sampled with a fixed seed. The citing opinions are never in the corpus.
2. **Queries drafted by a model.** `claude-fable-5-2` wrote a plain-English query for each candidate from the citing sentence, without reusing the quote's wording. The median share of a query's terms that also appear in its gold span is 0.0572.
3. **Three model reviews.** `claude-opus-5-5`, in a separate pass, rejected 49 of the 200 and passed 151. That review looked lenient, so the 151 were reviewed again with only the query and the gold span in 200 characters of context. A rule that rejected any gold span that does not make sense read alone rejected 76 of them for being fragments, which is a property of mined quotes and not an error. A third review judged those 76 on the complete sentence around the span and kept 72. Hidden decoys (a query paired with another item's span) were all rejected: 10 of 10, then 8 of 8.
4. **Version 2.** A seeded 120 of the 151 had been taken as version 1, split into tuning and held-out within each category. The later reviews removed 8 of them: 112 golden items, 66 tuning and 46 held-out.
5. **Hole filling, on the tuning split only.** A hole is a passage that answers a query and is not recorded as a gold span, so a config that finds it is scored as a miss. For the 55 tuning queries that some config missed, a model read the 1,209 passages the eight configs had retrieved and said 91 answered their query. A confirmation pass on the quoted text alone confirmed 81 of 91, with 20 of 20 hard negative controls rejected. 78 of the confirmed quotes were short enough to add.
6. **Version 3**, the current set: the same 112 items, with 78 gold spans added to 32 tuning items. The held-out items have their mined gold spans only.

The golden set is model-reviewed throughout ([ADR-0002](docs/adr/0002-golden-set-mined-from-quotes-queries-drafted-by-llm.md)). The drafter and the reviewer are different models of one family. Asked again without seeing its first verdict, the reviewer agreed with itself on 17 of 20 items; that is a model agreeing with itself minutes later, not agreement with a person.
<!-- /numbers -->

The one check by a person: a spot check of 20 items by the repo owner, a non-lawyer: 20 of 20 agreed. The owner reported this in conversation and did not fill in the sheet ([`docs/spot-check-20.md`](docs/spot-check-20.md)). It is not a review of the golden set.

[`golden/README.md`](golden/README.md) has every review's instructions, records, controls and limits.

## Results on the held-out split

<!-- numbers: docs/results/held-out-ladder.md -->
46 queries, scored once, after the recommended config was chosen. One query is 2.2 points of recall@10. The interval is a bootstrap 95% interval (10,000 resamples of the queries, seed 0).

<!-- These rows are copied from the Configs table of docs/results/held-out-ladder.md, which `exhibit report --split held-out` writes. tests/test_readme.py fails when they differ. -->
| Config | Chunk size | recall@10 | MRR@10 | Characters retrieved | Recall within 10,000 characters | recall@10, 95% interval |
| --- | --- | --- | --- | --- | --- | --- |
| keyword | 1000 | 0.1957 | 0.0993 | 9,986 | 0.1957 | [0.0870, 0.3261] |
| dense, bge-small | 1000 | 0.3696 | 0.2430 | 9,945 | 0.3696 | [0.2391, 0.5000] |
| dense, FLP modernbert | 1000 | 0.4783 | 0.2343 | 9,935 | 0.4783 | [0.3261, 0.6304] |
| hybrid, FLP | 1000 | 0.3696 | 0.1621 | 9,977 | 0.3696 | [0.2391, 0.5217] |
| hybrid, FLP + reranker | 1000 | 0.5652 | 0.3365 | 9,982 | 0.5652 | [0.4130, 0.6957] |
| **dense, FLP + reranker** | **1000** | **0.6522** | **0.3441** | **9,988** | **0.6522** | **[0.5000, 0.7826]** |
| dense, FLP + reranker, 500 | 500 | 0.4130 | 0.2014 | 4,993 | 0.5000 | [0.2826, 0.5652] |
| dense, FLP + reranker, 2000 | 2000 | 0.7391 | 0.4664 | 19,918 | 0.6739 | [0.6087, 0.8696] |

The row in bold is the recommended config. "bge-small" is `BAAI/bge-small-en-v1.5`, "FLP" is `freelawproject/modernbert-embed-base_finetune_512`, and the reranker is `BAAI/bge-reranker-v2-m3`.

- **Recall within 10,000 characters** reads a query's ranked chunks in order until the next would pass 10,000 characters. It does not reward a config for returning larger chunks: the top 10 at chunk size 2000 holds 19,918 characters.
- **These are lower bounds.** The held-out split has mined gold spans only, so a config that finds a different passage that answers the query is scored as a miss.
- **What the steps show.** Each step is compared with an earlier one on the same queries by a paired bootstrap. Dense retrieval with the FLP model against keyword search is +0.2826, interval [+0.1522, +0.4130]. Adding the reranker to it is +0.1739, [+0.0435, +0.3261]. Both intervals exclude zero. Chunk size 2000 against 1000 is within noise: the interval is [-0.0435, +0.2174] in the top 10 and [-0.1087, +0.1522] within 10,000 characters, so no direction is claimed.
- **Against the tuning split.** The tuning split scored on mined gold spans alone is the only tuning number these can be read against, and it is in the report beside each row. The configs fall in the same order by recall@10 on both splits, though an order is not a finding where the steps are within noise. 5 of 8 steps read the same on both in the top 10 and 4 of 8 within 10,000 characters; where they differ, one split is within noise and the other is not, and none points the other way.
<!-- /numbers -->

MRR@10 is 1 / rank of the first relevant chunk. The reports also give nDCG@10, which here is 1 / log2(rank + 1) of that same chunk, so it carries the same information as MRR@10.

The full report, with every step, the per-category tables, the reranker's truncation counts and the timings, is [`docs/results/held-out-ladder.md`](docs/results/held-out-ladder.md). The tuning split is in [`docs/results/tuning-ladder.md`](docs/results/tuning-ladder.md). Its headline numbers also count the gold spans that hole filling added, so they read higher and are not comparable with the table above.

## The recommendation

<!-- numbers: docs/results/recommendation.md, docs/results/held-out-ladder.md, docs/results/tuning-ladder.md -->
**Dense retrieval with the FLP model, the top 50 re-sorted by the reranker, at chunk size 1000.** The reasoning is in [`docs/results/recommendation.md`](docs/results/recommendation.md).

- **The rule** was fixed before the held-out split was scored: take the highest tuning recall within 10,000 characters; a config is tied with it only if the difference is within noise in both views, the top 10 and the 10,000-character budget; among tied configs prefer fewer parts, then less retrieved text.
- **The rule was reworded once.** Its first wording said only "within noise" and, applied literally, picked chunk size 500, which ties within the budget alone. The mismatch was caught on the tuning split, the rule was reworded the same day, and the held-out split was scored after that. It was not changed afterwards.
- **It is not the highest number on the held-out split.** Chunk size 2000 has recall@10 0.7391 against 0.6522, and 0.6739 against 0.6522 within 10,000 characters. Both differences are within noise, as they were on the tuning split. Chunk size 2000 returns 19,918 characters in the top 10 against 9,988, and 77.7% of its reranker pairs are over the reranker's 512-token limit and are truncated. The recommendation was made before these numbers existed and it stays.
- **What it costs.** The reranker is where the time goes: 145 s to score the 46 held-out queries on an Apple Silicon laptop, 3.1 s per query. Without it, dense retrieval with the FLP model alone has held-out recall@10 0.4783.
<!-- /numbers -->

## The gate

<!-- numbers: golden/baseline.json, golden/baseline-recommended.json, docs/results/recommendation.md -->
**In CI.** `.github/workflows/gate.yml` runs on every pull request: `uv sync --locked`, the tests, then the gate. The gate evaluates keyword search at chunk size 1000 over all 112 queries and compares it with the committed baseline, `golden/baseline.json` (recall@10 0.4018). It fails when recall@10 is more than 0.01 lower, or when the golden set version or the corpus manifest hash differs. The check named `gate` is required on `main`. No model, no paid API and no network beyond fetching the corpus.

It is a tripwire for regressions, not evidence that one config is better than another.

**What a failure looks like.** [Pull request #26](https://github.com/somen4898/exhibit/pull/26) makes keyword search index only the first 300 characters of each chunk. The unit tests pass and the gate fails. It is left open and unmerged. From [its failing run](https://github.com/somen4898/exhibit/actions/runs/50629963736/job/156226612502):

```
gate FAILED: recall@10 went from 0.4018 to 0.2589 over 112 queries; the gate allows a drop of 0.01.
26 flipped queries (rank of the first relevant chunk in the top 10, baseline -> this run):
  q-4340327  commercial  rank 6 -> none
  q-4340450  criminal  rank 4 -> none
  q-4340529  civil-procedure  rank none -> 3
  ...
```

**The recommended config is gated locally, not in CI.** It was measured on a GitHub hosted runner (4 cores, no GPU): 141.7 s to embed 500 chunks and 76.5 s to score 100 reranker pairs. That projects to about 345 minutes on a full cache miss and 71 minutes whenever a change means every pair is scored again. The limits set before measuring were 90 and 30 minutes. So the recommended config has its own baseline, `golden/baseline-recommended.json` (recall@10 0.7589 over the 112 queries, computed on an Apple Silicon laptop, device `mps:0`), and a local check that takes about 8 seconds from caches.

Both baselines are over all 112 queries, with the gold spans that hole filling added to the tuning items, so they are not comparable with the held-out table.

Two things follow, and both are limits. Nothing enforces the local check: a change that degrades only dense retrieval or the reranker passes CI. And its baseline belongs to one machine's MPS device: on another device the embeddings are rebuilt and the hits may not match.
<!-- /numbers -->

## Error analysis

<!-- numbers: docs/results/error-analysis.md -->
The recommended config fails 11 of the 66 tuning queries, scored with the gold spans that hole filling added, so this is not comparable with the held-out table. Each failure has one cause ([`docs/results/error-analysis.md`](docs/results/error-analysis.md)):

| Cause | Failures |
| --- | --- |
| ranking | 5 |
| right opinion but wrong passage | 3 |
| golden-set error | 3 |
| gold span split across chunks | 0 |
| vocabulary mismatch | 0 |
| wrong opinion | 0 |

In all 11 failures a top-10 chunk came from the right opinion. The search finds the opinion and misses the place in it. In the 5 ranking failures the relevant chunk was among the 50 chunks the reranker read and it ranked it 13th to 24th, so the reranker's ordering is the first thing to try. None of that was tried, and 11 failures are too few to rank the ideas.

The 3 golden-set errors are holes that hole filling missed. They were not added; the golden set stays at version 3. The facts behind each label are computed; the labels were given by two models in separate passes, which agreed on 10 of 11.
<!-- /numbers -->

## Answer grading: run on local models only

<!-- numbers: docs/results/answer-grading.md -->
`exhibit answers` generates an answer to each query from retrieved chunks and has a judge mark it for faithfulness and answer relevance. It was designed for Claude models, and **it has never run on them**: the repo owner decided not to spend the money (estimate $4.67, made without any call). It has run once on free local models through Ollama, `qwen3.5:9b` answering and `gemma3:12b` judging, with the same prompts, on the 46 held-out items:

| Run | Judged | Errors | Faithfulness | Answer relevance | Both |
| --- | ---: | ---: | ---: | ---: | ---: |
| keyword | 45 | 1 | 44 (97.8%) | 43 (95.6%) | 42 (93.3%) |
| config | 45 | 1 | 45 (100.0%) | 45 (100.0%) | 45 (100.0%) |
| gold | 39 | 7 | 37 (94.9%) | 39 (100.0%) | 37 (94.9%) |
| none | 38 | 8 | 5 (13.2%) | 32 (84.2%) | 3 (7.9%) |

`config` is the recommended config, `gold` hands over the gold spans and `none` hands over nothing. Errors are judge responses that break its own rules, not fails.

What this shows: the judge tells answers written from passages apart from answers written without any. What it does not show: whether better retrieval gives better answers. Faithfulness here means "supported by the passages the generator was handed", so an answer drawn from the wrong passages still passes, and keyword scores as high as gold. Checked against a stronger model's blind labels (`claude-opus-5-5`, a model, not a person) on 40 answers, the judge passed all 7 answers given passages that the labeller failed. The keyword and config runs differ by 3 answers, within the noise of 46 items. These numbers describe a 9B and a 12B local model, not the Claude models. [`docs/results/answer-grading.md`](docs/results/answer-grading.md) has the validation, the errors, wall times and the commands. Every response is committed, so a re-run makes no model call.
<!-- /numbers -->

## Limitations

<!-- numbers: golden/README.md, docs/results/error-analysis.md, docs/results/held-out-ladder.md, docs/results/tuning-ladder.md, docs/results/recommendation.md, golden/word_overlap.txt, golden/mining_funnel.txt -->
**The golden set**

- It is reviewed by a model, not by a lawyer or any other person. The owner's spot check of 20 items, described above, is not a review. The drafter and every reviewer are models of one family and may share blind spots.
- It is small: 112 items, 46 of them held-out. One held-out query is 2.2 points of recall@10 and every interval is wide. The recommended config's held-out recall@10 could plausibly be anywhere from 0.50 to 0.78.
- Queries are drafted by a model from the citing sentence, not asked by lawyers. They paraphrase heavily (median word overlap 0.0572), which is hard on keyword search. Real queries may share more words with the opinions.
- Holes were filled on the tuning split only, so tuning and held-out numbers are not comparable, and held-out numbers are lower bounds.
- Hole filling read only what these eight configs retrieved, which favours them on the tuning split. It also left out 46 passages that already held a gold span, so text next to a mined span was never read for holes.
- The error analysis found three such holes. They were not added.
- 5 tuning queries have 5 or more gold spans, which marks them as generic questions. They stay in the set.
- Not every item passed the same test: 58 were kept on the gold span alone and 54 on the sentence around it. The decoys show the reviewer catches a passage about something else, not one that half answers the query.
- The self-agreement rate, 17 of 20, is a model agreeing with itself minutes later.
- Good-law status is not assessed. A gold span can come from an opinion that was later reversed or overruled, and the scoring does not know.

**The corpus**

- One slice: 1,000 opinions, the cited opinions of the golden items plus distractors drawn from the other opinions that F.3d volumes 800 to 803 quote. Nothing here says how a config does on other courts, other years or a corpus a thousand times larger.

**The measurements**

- The required gate covers keyword search only. The local gate on the recommended config is not enforced, and its baseline is specific to one machine's MPS device.
- Answer grading ran only on a 9B and a 12B local model. Its faithfulness criterion checks support by the passages handed over, not correctness, and the local judge passed every answer given passages that a stronger model's labels failed. It says nothing about retrieval quality. Retrieval is the only thing measured.
- At chunk size 2000 the reranker truncates most pairs (77.7% on the held-out split, 78.6% on the tuning split), so it ranks those chunks without seeing their ends.
- Relevance is yes or no and depends on one threshold, half of a gold span's characters.
- Timings are from one laptop that was shared with other work. Devices were compared only for the smaller embedding model.
- The recommendation rule was reworded once after its first result was seen on the tuning split.
<!-- /numbers -->

## What was tried and did not help

<!-- numbers: docs/results/held-out-ladder.md, docs/results/tuning-ladder.md, docs/results/recommendation.md, golden/README.md -->
- **Hybrid fusion.** Fusing keyword results into dense results gave held-out recall@10 0.3696 against 0.4783 for dense alone. That difference is within noise on the held-out split ([-0.2174, +0.0000]) and excludes zero on the tuning split scored on mined gold spans alone ([-0.2576, -0.0303]). With the reranker on top, hybrid has 0.5652 against 0.6522 for dense, which excludes zero on the held-out split ([+0.0217, +0.1739] for dense over hybrid) and is within noise on the tuning split. Neither split shows a gain from adding keyword search.
- **Chunk size 500.** Held-out recall@10 0.4130 against 0.6522 at chunk size 1000, and 0.5000 against 0.6522 within 10,000 characters; both intervals exclude zero. It also doubles the chunks to embed: 112,873 against 56,603.
- **Chunk size 2000 on an equal budget.** Its recall@10 is 0.7391 against 0.6522, within noise, while it returns twice the text. Within the same 10,000 characters it has 0.6739 against 0.6522, also within noise. Nothing here shows the larger chunks find more.
- **A strict review rule: any fragment is rejected.** The second review rejected 76 of 151 items for being fragments. A mined quote often starts or stops mid-sentence, and the chunk that holds it carries the rest of the sentence, so the rule was dropped: the third review kept 72 of the 76 on the sentence around the span.
- **A CPU-only torch pin in CI.** Pinning one through `tool.uv.sources` had no effect, because torch is not a direct dependency. The install was not the problem either: 29 s for a 5.7 GB environment.
- **Gating the recommended config in CI.** Projected at about 345 minutes on a full cache miss against a limit of 90, and 71 minutes to score every pair again against a limit of 30. The fallback above was taken.
<!-- /numbers -->

## Reproduce

Needs [uv](https://docs.astral.sh/uv/), which installs Python 3.13 itself. Everything is free and local; nothing calls a paid API.

**1. Tests, corpus, the CI gate and the keyword row.** No model, any machine.

```
git clone https://github.com/somen4898/exhibit && cd exhibit
uv sync --locked
uv run pytest                                                               # offline, a few seconds
uv run exhibit fetch --data-dir data --manifest golden/corpus_manifest.json # downloads the corpus from static.case.law, one file at a time, and verifies every checksum; several minutes
EXHIBIT_CORPUS=data/opinions uv run pytest -m gate                          # the gate CI runs
uv run exhibit evaluate --corpus data/opinions --manifest golden/corpus_manifest.json \
    --golden-set golden/golden_set.jsonl --split held-out                   # the keyword row; the last line has its recall@10 and MRR@10
```

**2. The whole table.** Needs torch and three models, which the first run downloads from Hugging Face into `data/hf`.

```
uv sync --locked --extra dense
HF_HOME=data/hf uv run exhibit report --split held-out --corpus data/opinions --cache-dir data/index
git diff docs/results/held-out-ladder.md                                    # only the Timing table should differ
```

<!-- numbers: docs/results/held-out-ladder.md, docs/results/tuning-ladder.md, docs/results/recommendation.md -->
What a cold run costs, as measured on an Apple Silicon Mac with MPS while it was shared with other work:

- Embedding the corpus, once per embedding model and chunk size: 297 s for bge-small, and 1,418 s, 2,177 s and 1,436 s for the FLP model at chunk sizes 1000, 500 and 2000.
- Reranker scoring, once per reranked config: 118 s to 333 s for the 66 tuning queries and 83 s to 223 s for the 46 held-out queries. The held-out report scores both splits, because it prints the tuning column beside each row.
- After that everything is cached in `data/index`, and a report is written from the caches without scoring anything again.

On a CPU it is far slower: a GitHub hosted runner took 141.7 s to embed 500 chunks of the 56,603.
<!-- /numbers -->

Results on another device can differ. The device is part of the cache key, embeddings differ in their last digits between devices, and a near-tie between two chunks can then fall the other way. The committed reports were computed on MPS; expect the same file there, and close but not always identical numbers elsewhere.

**3. The rest.**

```
HF_HOME=data/hf uv run exhibit report --corpus data/opinions --cache-dir data/index          # the tuning ladder
HF_HOME=data/hf uv run exhibit error-analysis --corpus data/opinions --cache-dir data/index  # the error analysis
EXHIBIT_CORPUS=data/opinions EXHIBIT_CACHE=data/index HF_HOME=data/hf \
    uv run --extra dense pytest -m recommended_gate -s                                       # the local gate, MPS only
```

Add `HF_HUB_OFFLINE=1` once the models are downloaded, and nothing touches the network. Every other command, its flags, the file formats and the cache keys are in [`docs/reference.md`](docs/reference.md).

## Where things are

| | |
| --- | --- |
| [`docs/results/`](docs/results/) | The reports: both ladders, the recommendation, the error analysis and its listing, self-agreement, answer grading |
| [`golden/`](golden/) | The golden set, every review record, the corpus manifest, the baselines; [`golden/README.md`](golden/README.md) is its provenance |
| [`docs/reference.md`](docs/reference.md) | Commands, formats, caches |
| [`GLOSSARY.md`](GLOSSARY.md) | The terms used here, each with one meaning |
| [`docs/adr/`](docs/adr/) | Decisions: the corpus, how the golden set is built, deduplication |
| [`docs/research/`](docs/research/) | The research behind the design |
