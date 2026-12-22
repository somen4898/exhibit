# Handoff: Exhibit (start here)

Design is finished and approved (2026-12-19). The build is under way, one ticket at a time; see "What is built" below for the current state.

## Where things are

- **Spec:** GitHub issue #1 on `somen4898/exhibit`. Approved by the user. The repo was made public on 2026-12-20 at the owner's instruction, so Actions minutes are free and branch protection is available.
- **Tickets:** issues #2 to #13, titled `01:` to `12:`, sub-issues of #1 with native blocked-by links. Closed tickets are listed under "What is built".
- **Vocabulary:** `GLOSSARY.md`. Use its terms in code, tests and issues.
- **Decisions:** `docs/adr/` (0001 corpus choice, 0002 how the golden set is built).
- **Research:** `docs/research/` 00 to 04. File 04 is the methodology the spec follows.
- **Prototype:** `.scratch/prototype-mining-yield/` (uncommitted, throwaway). `RESULTS.md` has the mining funnel and the embedding timings; ticket 02 reuses its quote locator.

## What is built

**Ticket 01 (#2, PR #14, merged 2026-12-19): the evaluate operation on a fixture corpus.**

- Project: Python 3.13 with `uv`; runtime deps NumPy, `bm25s`, PyStemmer; pytest for tests. `uv sync && uv run pytest` (15 tests, no network).
- Command: `uv run exhibit evaluate --corpus DIR --golden-set FILE [--chunk-size 1000] [--retrieval keyword|oracle|null]`. The CLI is `src/exhibit/__main__.py`, argparse subparsers; later tickets add subcommands there.
- `exhibit.evaluate`: `Config(chunk_size, retrieval, chunk_overlap=0.15)`, `load_corpus(dir) -> {opinion id: stored text}` (one `<opinion id>.txt` per opinion, read as bytes so offsets never shift), `load_golden_set(path)` (JSONL; each item has `id`, `query`, `category`, `gold_spans: [{opinion_id, start, end}]`), and `evaluate(config, golden_set, corpus) -> {config, aggregates: {queries, recall@10, mrr@10, ndcg@10}, queries: [{id, category, recall@10, mrr@10, ndcg@10, results: [{chunk_id, opinion_id, start, end, text, relevant}]}]}`.
- `exhibit.keyword.keyword_search(texts) -> search(query, k)`: BM25 (`bm25s` Lucene variant, k1 = 1.5, b = 0.75, English stopwords, Snowball stemmer). Only chunks sharing a term with the query are returned, so a query can have fewer than 10 results.
- Chunk id is `opinion_id:start-end`; ties go to the lower (opinion id, start). Chunk step is size minus round(15% of size); the last chunk ends at the opinion's end.
- The oracle run and the null run are retrieval methods of a config.
- Decision (orchestrator, spec was silent): nDCG@10 counts only the first relevant chunk, `1 / log2(rank + 1)`, because gold spans are alternatives. It therefore moves with the same rank as MRR@10. The README must say so wherever nDCG is reported.
- Not built yet: per-category aggregates, the golden set version field, a config file format, characters retrieved, latency.

**Ticket 02 (#3, PR #15, merged 2026-12-20): fetch and mine.** Standard library only. 35 tests.

- Shared data directory (git-ignored, one copy for every worktree): `/Users/somen/PycharmProjects/legal-retrieval-eval/data`, 732 MB. `cache/` mirrors static.case.law; `opinions/<opinion id>.txt` is each opinion's stored text (casebody opinion texts joined with `\n`, UTF-8), the format `exhibit evaluate --corpus` reads; `manifest.json` is the working manifest of all 3,430 stored opinions; `mining/all_candidates.jsonl` has every candidate and the stage it reached.
- `uv run exhibit fetch --data-dir DIR --volumes 800 803` fetches what mining needs (one request at a time, 0.25 s pause, cached, retries a dropped connection) and verifies every sha256. `uv run exhibit fetch --data-dir DIR --manifest FILE` fetches and verifies exactly the opinions FILE lists. A re-run downloads 0 files. A checksum mismatch exits 1 naming the opinion.
- Manifest format: `{opinion id: {"path": "/us/547/0198-01", "sha256": <of the stored text bytes>, "cites": [...]}}`; fetch needs only `path` and `sha256`.
- `uv run exhibit mine --data-dir DIR --volumes 800 803 --out golden/candidates.jsonl` is offline and deterministic (seed 0). Funnel for F.3d 800 to 803: 437 citing opinions, 5,155 candidates, 2,148 located, 1,892 on the pin-cited page, 1,457 clean, 344 citing opinions with a clean candidate, 200 sampled. No widening was needed. All 13 circuits are represented.
- `golden/candidates.jsonl` (committed, 200 lines), keys: `citing_opinion`, `citing_cite`, `court`, `citing_sentence`, `quote`, `cited_opinion`, `cited_cite`, `pin_cite`, `pin_cite_end`, `start`, `end`, `context_before`, `context_after`. Opinion ids are strings. The gold span is `stored_text[start:end]`; it includes text an ellipsis left out (up to 400 characters).
- `exhibit.quote_locator.locate_quote(quote, text) -> (start, end) | None` (None when absent or matched twice).
- ADR-0003: the source gives one opinion a different case id under each parallel reporter, so opinions are deduplicated by shared citation across reporter volumes, not by case id alone.
- Clean = located (unique), on the pin-cited page, not a quotation of a third opinion, and quoted by only one citing opinion in the range.
- Distractor pool for ticket 03: the 1,603 distinct `cited_opinion` ids of located candidates in `mining/all_candidates.jsonl`. Some stored opinions are also citing opinions in volumes 800 to 803 (4 of the 200 sampled citing opinions are stored); citing opinions used for golden items must stay out of the corpus.
- Accepted gaps: block quotes without quote marks are not detected; boilerplate that appears in several cited opinions is not detected; parallel printings that do not list each other's citation are not merged; `exhibit mine` always reads `DATA_DIR/manifest.json`; a leading `[w]hen` can match "Then".
- `data/opinions/` holds all 3,430 stored opinions, more than the final corpus, so evaluating on the real corpus needs a way to load only the opinions a manifest lists (ticket 03).

**Ticket 03 (#4, PR #16, merged 2026-12-20): golden set v1 and the fixed corpus.** 54 tests.

- `golden/golden_set.jsonl`: 120 golden items, version 1 (an integer `version` field on every item), 72 tuning and 48 held-out. Keys: `id` (`q-<citing opinion id>`), `version`, `query`, `category`, `gold_spans`, `citing_opinion`, `review` (accepted or reworded), `drafter`, `reviewer`, `split` (tuning or held-out). `load_golden_set` is unchanged.
- Drafter `claude-fable-5-2`, reviewer `claude-opus-5-5` in a separate pass with a fresh context: different models, same family. Of 200 candidates, 151 passed (144 accepted, 7 reworded) and 49 were rejected (30 boilerplate, 18 fragment, 1 not answered); a seeded 120 are used. All 200 decisions are in `golden/review.jsonl`. The review may be lenient; the worker flagged q-4340862, q-4340924, q-4347345 and q-6055613 as borderline accepts.
- Seven categories by area of law, defined in `golden/categories.json`: civil-procedure, commercial, constitutional, criminal, labor-employment, regulatory, sentencing-postconviction (12 to 25 items each). Split is 60/40 within each category, seed 0.
- `golden/corpus_manifest.json`: 1,000 opinions (119 cited opinions of golden items plus 881 seeded distractors), 47,831,856 characters, 56,603 chunks at chunk size 1000. All 419 mined citing opinions are excluded. `exhibit.evaluate.manifest_hash(path)` is the sha256 of the file: `2ca28a8dc3f194a9aca17d309edd8317f671a85758d2664261a63c17bfecbd90`.
- Evaluate on the real corpus: `uv run exhibit evaluate --corpus <data>/opinions --manifest golden/corpus_manifest.json --golden-set golden/golden_set.jsonl --chunk-size 1000 [--retrieval keyword|oracle|null]`; in code, `load_corpus(dir, manifest_path)`. `uv run exhibit fetch --data-dir <data> --manifest golden/corpus_manifest.json` fetches and verifies exactly the corpus (1,000 JSON files on an empty cache).
- Sanity run (not the baseline): oracle 1.0, null 0.0, keyword recall@10 0.2667, MRR@10 0.1204, nDCG@10 0.1545, about 6 s. Keyword search is low because queries paraphrase heavily: median word overlap 0.0588, 34 queries share no term with their gold span; recall@10 is 0.1667 on the low-overlap half and 0.3667 on the high-overlap half. One point of recall is 1.2 queries of 120.
- Word overlap: `exhibit.golden.word_overlap(golden_set, corpus) -> {overlap, median, low, high}`; the v1 report is `golden/word_overlap.txt`. Other commands: `exhibit review-sheet`, `record-review`, `golden-set`, `corpus-manifest`, `overlap`, `spot-check`. `exhibit.keyword.tokenize` is now public.
- `golden/review.jsonl` cannot be regenerated from git (it needs the session's drafts and decisions); the manifest needs the shared data directory.
- Owner spot check: `docs/spot-check-20.md` (20 seeded items). The owner said on 2026-12-20 they will do it. Until the agreement rate is recorded here, nothing may say it was done.

**Ticket 04 (#5, PR #17, merged 2026-12-20): baseline, gate and CI.** 64 tests plus the gate test.

- `exhibit.gate.compare(baseline, current) -> {passed, message, flipped}`. Hits are compared as exact fractions; a drop of exactly 0.01 passes. A different golden set version, corpus manifest hash or set of golden item ids fails with its own "cannot be compared" message. A flipped query is one that went from hit to miss or back; each is listed with category and old and new rank.
- `golden/gate_config.json` is the gate config, one record: `{"chunk_size": 1000, "retrieval": "keyword"}`. Ticket 09 changes it there.
- `uv run exhibit baseline --corpus <data>/opinions` is the only thing that writes `golden/baseline.json` (golden set version, corpus manifest hash, config, aggregates, per-query id, category, metrics and `rank` of the first relevant chunk). Byte-identical across runs. Baseline on golden set v1: recall@10 0.2667, MRR@10 0.1204, nDCG@10 0.1545 over 120 queries.
- Gate test: `EXHIBIT_CORPUS=<data>/opinions uv run pytest -m gate` (about 8 s). Plain `uv run pytest` deselects it. With the corpus missing it fails, it does not skip.
- `.github/workflows/gate.yml`: on pull requests and pushes to main; job `tests-and-gate` (uv sync, tests, restore `data/opinions` from the Actions cache keyed on the manifest's hash, `exhibit fetch --manifest`, gate), then job `gate`, which always runs and fails unless the first succeeded. Measured on a hosted runner: cache miss 6 min 2 s (5 min 16 s of it fetching 1,000 files), cache hit 55 s, gate step 8 to 13 s. The keyword index is rebuilt every run, not cached.
- Branch protection on `main` (set by the orchestrator, 2026-12-20): the `gate` check is required; admins are not enforced, so the orchestrator can still push HANDOFF, glossary and ADR edits. A pull request that changes the golden set must refresh the baseline with `exhibit baseline` in the same pull request or the gate fails, by design.
- Observation, cause not established: keyword recall@10 moves a lot with chunk size on v1 (0.1250 at 500, 0.2667 at 1000, 0.6917 at 4000). Gold spans are short (median 129 characters), so this is probably larger chunks carrying more context words for paraphrased queries, the effect the fixed 10,000-character budget in ticket 07 exists to control. Tickets 07 and 09 must report it, not explain it away.

**Ticket 03b (no issue, PR #18, merged 2026-12-20): strict later reviews, golden set v2.** Asked for by the owner because the first review looked lenient. 86 tests.

- **Golden set v2 is the current set: 112 golden items, `"version": 2`, 66 tuning and 46 held-out.** It is v1's 120 minus 8; survivors keep id, query, category, split and gold spans. No top-up. Everything above that says 120 items or v1 numbers describes v1.
- Second review (`golden/review2.jsonl`): `claude-opus-5-5`, fresh context, limited context (only the query and the gold span marked in 200 characters of context each side; no citing sentence, case names, category or earlier decisions). Of 151 items: 70 kept, 76 fragment, 4 not-answered, 1 leak. 10 of 10 hidden decoys (mismatched query and span) rejected.
- Third review (`golden/review3.jsonl`): the 76 fragment items again, same reviewer and context, judged on whether the complete sentence or sentences containing the gold span answer the query: 72 kept, 4 not-answered. 8 of 8 decoys rejected.
- Keep rule (orchestrator decision): a golden item is kept when the passage at its gold span answers the query; the gold span itself may be a fragment of that passage, because it is a verbatim mined quote and only marks the location. Gold spans were not changed.
- Removed from v1: q-4340862, q-4341952, q-4346837, q-4347070 (not answered), q-4346328 (leak), q-4340165, q-4342018, q-6055613 (not answered on the containing sentence).
- Items carry `reviewer`, `second_review` (kept or fragment), `second_reviewer`, and for fragment items `third_review` and `third_reviewer`. Formats are in `golden/README.md`.
- Baseline refreshed for v2: keyword at chunk size 1000, recall@10 0.2679, MRR@10 0.1178, nDCG@10 0.1527 over 112 queries. One point of recall is 1.12 queries. Median word overlap 0.0572. Corpus manifest and its hash are unchanged, so cached embeddings stay valid.
- Caveats to carry into the README: 58 items passed the harder test (span alone) and 54 the easier one (containing sentence); second-review sheets differed in strictness (kept share 6 of 22 to 15 of 22); decoys only prove the reviewer catches a gross mismatch; all three reviewers and the drafter are Claude models.
- `docs/spot-check-20.md` was regenerated from v2 (20 seeded items). Its instruction says "if the gold span answers the query"; under the keep rule read that as "the sentence containing the marked text answers the query". Still not done by the owner.

**Ticket 05 (#6, PR #19, merged 2026-12-20): dense retrieval.** 96 tests.

- `Config` has `embedding_model: str | None = None`; `retrieval` is one of keyword, dense, oracle, null. A `None` field is left out of a result's `config`, so keyword output and the baseline are unchanged. `evaluate(config, golden_set, corpus, embedder=None, cache_dir="data/index")`; a dense result also has `dense: {cache_key, device, max_tokens, chunks, over_limit}`.
- `src/exhibit/dense.py`: `MODELS` (prefixes and input limits, checked against the model cards: bge-small uses "Represent this sentence for searching relevant passages: " on queries only, limit 512; the FLP model uses "search_query: " and "search_document: ", limit 8,192), `load_embedder(model, device=None)` (an object with `query_prefix`, `document_prefix`, `max_tokens`, `device`, `embed(texts, prefix)`, `count_tokens(texts, prefix)`; tests pass a fake of the same shape), `cache_key(config, corpus, embedder)`, `dense_search(config, corpus, chunks, embedder, cache_dir) -> (search(query, k), report)`. Exact cosine in NumPy, ties to the lower chunk id, any k.
- Cache: `<cache_dir>/<key>.npz` (unit-length float32 vectors and the over-limit count). The key covers the corpus texts, chunk size, overlap, model, both prefixes, input limit and device. Real caches in `<data>/index`: `66da1a61a53efe31` (bge-small, MPS, chunk size 1000), `655021aa19517ab3` (bge-small, CPU), `77b9042ecb20db19` (FLP, MPS).
- Install: `uv sync --extra dense` (sentence-transformers 6.3.0, torch 2.16.0). A plain `uv sync --locked`, which CI runs, installs no torch; loading a model without the extra raises a RuntimeError naming the command.
- Run: `HF_HOME=<data>/hf HF_HUB_OFFLINE=1 uv run exhibit evaluate --corpus <data>/opinions --manifest golden/corpus_manifest.json --golden-set golden/golden_set.jsonl --chunk-size 1000 --split tuning --retrieval dense --embedding-model <model> --cache-dir <data>/index [--device cpu|mps]`. `--split tuning|held-out` is new. Model files are in `<data>/hf` (700 MB, both embedding models; the reranker is not there yet, it is under the prototype's `data/hf`).
- Tuning split, golden set v2, 66 queries, chunk size 1000 (recall@10 / MRR@10 / nDCG@10): keyword 0.3182 / 0.1308 / 0.1738; bge-small 0.4545 / 0.1812 / 0.2461; FLP 0.5303 / 0.2103 / 0.2863. One query is 1.5 points on this split. The held-out split has not been scored for dense configs.
- Build times on this machine while shared: bge-small 297 s on MPS, 1,055 s on CPU; FLP 1,418 s on MPS. A cached run takes about 4 s.
- MPS versus CPU (bge-small): vectors differ by at most 4.2e-7; the top 10 was identical for 66 of 66 tuning queries. Not measured for FLP. Output is byte-identical across runs on the same device.
- Over-limit chunks at chunk size 1000: bge-small 4 of 56,603 (truncated to 512 tokens); FLP 0.
- For ticket 09: a dense gate config needs CI to install `--extra dense` (Linux torch from PyPI is large; look at a CPU-only index), to cache `data/index` and the model files, and to expect a CPU cache key.

### Ticket 06: hybrid fusion and reranker (merged, PR #20)

- `Config` gains `reranker: str | None = None`; `retrieval` also takes `hybrid`. `evaluate(config, golden_set, corpus, embedder=None, cache_dir="data/index", reranker=None)`. A reranked result has `rerank: {cache_key, device, max_tokens, pairs, over_limit, reordered, hits_gained, hits_lost}`.
- Hybrid: reciprocal rank fusion (k 60) of the top 100 of keyword and the top 100 of dense, `fuse` in `evaluate.py`, ties to the lower chunk id. Needs `--embedding-model`.
- Reranker: `BAAI/bge-reranker-v2-m3` (`src/exhibit/rerank.py`) re-sorts the top 50 of any retrieval method; its top 10 are the results. Raw scores, input limit 512 tokens, over-limit pairs counted and truncated. Installs with `--extra dense`. Model files are now in `<data>/hf` (2.27 GB).
- Reranker cache: `<data>/index/rerank-e37da7c4effab6db.json` (MPS). An entry is one query plus its exact list of 50 chunks, so every new chunk size or retrieval method costs about 330 s per 66 queries on MPS; cached runs take 14 to 20 s. Run reranker configs one at a time: two runs writing the file at once lose each other's entries.
- Run: add `--retrieval hybrid` and/or `--reranker BAAI/bge-reranker-v2-m3` to the evaluate command of ticket 05.
- Tuning split, chunk size 1000, FLP model (recall@10 / MRR@10 / nDCG@10), re-run by the orchestrator: hybrid 0.3939 / 0.2020 / 0.2480; hybrid + reranker 0.6212 / 0.3462 / 0.4120; dense + reranker 0.6364 / 0.3480 / 0.4180. Hybrid alone is below dense alone (0.5303): keyword search is weak here and fusion drags dense down. The reranker changed the top 10 of 66 of 66 queries.
- Not done: no CPU reranker run (ticket 09 would need a CPU cache key and timing; the prototype measured about 6 pairs a second), hybrid with bge-small not run.
- Orchestrator decision for ticket 07: the ladder gets one step beyond the spec's, dense plus reranker at 1000, because the spec's ladder would otherwise hide the strongest config.

### Ticket 07: comparison report (merged, PR #21)

- `uv run exhibit report --corpus <data>/opinions --cache-dir <data>/index` (with `HF_HOME=<data>/hf HF_HUB_OFFLINE=1`, needs `uv sync --extra dense`) writes `docs/results/tuning-ladder.md` from the caches in about 45 s. Only the rows of its last table, Timing, change between runs on the same machine (checked by the orchestrator).
- `src/exhibit/report.py`: `LADDER`, a list of (name, Config, name of the step it is compared with or None), adding a config is adding a line; `paired_comparison(before, after, metric="recall@10", resamples=10_000, seed=0) -> {gained, lost, difference, interval, reading}` (paired bootstrap, percentile method, standard library); `ladder_report(...) -> markdown`.
- `evaluate` results gain, per query and in aggregates, `characters@10` and `recall@budget` (budget 10,000 characters, read in rank order from the top 100, or from the 50 a reranker re-sorted; a chunk counts its full length), a `timing` block (the only part that differs between runs) and `by_category`. `golden/baseline.json` gained the two aggregate fields; its recall numbers are unchanged.
- Tuning split, 66 queries (recall@10 / MRR@10 / nDCG@10 / recall within 10,000 characters): keyword 0.3182 / 0.1308 / 0.1738 / 0.3182; bge-small 0.4545 / 0.1812 / 0.2461 / 0.4545; dense FLP 0.5303 / 0.2103 / 0.2863 / 0.5303; hybrid FLP 0.3939 / 0.2020 / 0.2480 / 0.3939; hybrid + reranker 0.6212 / 0.3462 / 0.4120 / 0.6212; dense + reranker 0.6364 / 0.3480 / 0.4180 / 0.6364; dense + reranker at 500: 0.4848 / 0.2489 / 0.3041 / 0.5606; at 2000: 0.7273 / 0.4727 / 0.5346 / 0.6818.
- What the intervals say: both dense models beat keyword; hybrid is worse than dense (interval excludes zero); the reranker on hybrid is a clear gain; the reranker on dense is +0.106 with an interval of [0.000, +0.212], reported as within noise; dense + reranker against hybrid + reranker is within noise; chunk size 500 is worse in the top 10 view and within noise within the budget; 2000 against 1000 is within noise in both views.
- For ticket 09: at chunk size 2000, 78.6% of reranker pairs are over its 512-token limit and get truncated; 2000 leads the top 10 view only because it returns twice the text.
- Caches added in `<data>/index`: FLP embeddings `3be4b83830d1df99` (500) and `437768cdce6df0c6` (2000); reranker scores for dense FLP at 500 and 2000; `rerank-e37da7c4effab6db.seconds.json` keeps first-run scoring times.

### Ticket 08: hole filling, golden set v3, blind re-label (merged, PR #23)

- Golden set is **version 3**: the same 112 items (66 tuning, 46 held-out). 32 tuning items gained 78 extra gold spans found by hole filling; held-out items changed only in `version`. An added span is `{opinion_id, start, end, source: "hole-filling", reviewer, justification, confirmed_by, confirmation}`; the mined span stays first and is marked `source: "mined"` on items that have holes. `gold_spans` is a list of any length; any one relevant chunk is a hit.
- How: `exhibit hole-listing` pooled the top 10 of all 8 ladder configs for the 55 tuning queries some config missed (1,209 merged passages). First pass (claude-opus-5-5, query and passage only): 91 yes; easy controls 15 of 15 and 15 of 15. The orchestrator asked for a confirmation pass (query and the quoted text in 200 characters of context): 81 of 91 confirmed, hard negative controls 20 of 20 rejected, positives 10 of 10 kept. Only confirmed holes with a span of at most 500 characters were added. Records: `golden/hole_review.jsonl`, `golden/hole_confirmation.jsonl`; `exhibit golden-set` rebuilds the set from the records and a test checks it.
- Generic queries: 5 tuning queries have 5 or more gold spans (q-4340844 has 20, q-4347153 has 10). Reported, not changed.
- Blind re-label: the reviewer agreed with its own earlier verdict on 17 of 20 (`golden/relabel.jsonl`, `docs/results/self-agreement.md`). It is a model agreeing with itself minutes later, and the file says so.
- Baseline regenerated (keyword, 1000, v3, 112 queries): recall@10 0.4018, MRR@10 0.1820, nDCG@10 0.2335. All new hits are tuning queries.
- Tuning v3, 66 queries (recall@10 / recall within 10,000 characters): keyword 0.5455 / 0.5455; bge-small 0.6667 / 0.6667; dense FLP 0.7121 / 0.7121; hybrid 0.5758 / 0.5758; hybrid + reranker 0.8182 / 0.8182; dense + reranker 0.8333 / 0.8333; dense + reranker 500: 0.6818 / 0.7424; 2000: 0.8636 / 0.8182. The report keeps a "mined gold spans only" column equal to the v2 numbers.
- Readings on v3: dense FLP beats keyword; bge-small against keyword is within noise; hybrid is worse than dense; the reranker is a gain on both hybrid and dense (intervals exclude zero); dense + reranker against hybrid + reranker, and 2000 against 1000, are within noise; 500 is worse in the top 10 view.
- **Tuning numbers are not comparable with held-out numbers**: holes were filled on tuning only, so held-out is scored on mined spans alone and reads lower.
- Known and not fixed: `exhibit corpus-manifest` on v3 would draw different distractors because it reads all gold spans (ticket 09 is asked to fix or guard it).

### Orchestrator decision: the recommended config (2026-12-20)

Rule, fixed before the held-out split is scored: take the highest tuning recall within 10,000 characters; a config is tied with it only if its difference is within noise in both views (the top 10 and the budget); among tied configs prefer fewer parts, then less retrieved text in the top 10. (The first wording said only "within noise" and, read literally, picked chunk size 500, which ties within the budget alone. Ticket 09's worker stopped on this before scoring held-out; the orchestrator reworded the rule the same day, and the recommendation document must say so.) Result: **dense retrieval with the FLP model plus the reranker at chunk size 1000**. Hybrid plus reranker is tied but adds keyword search for nothing; chunk size 2000 is tied within the budget, returns twice the text in the top 10 and has 79% of reranker pairs truncated. Ticket 09 writes this up and scores the held-out split once; ticket 10 analyses this config's tuning failures.

### Ticket 11: answer grading, built and never run (merged, PR #22; issue #12 closed with reduced scope)

- **Owner decision, 2026-12-20: the paid runs will not be made.** No API call was ever made. No answer-quality number exists and the judge is unvalidated; `docs/results/answer-grading.md` says so and the README must too. Do not make any paid API call.
- `src/exhibit/answers.py` and `exhibit answers estimate|preflight|run|sample|validate`, tested offline with a fake client; the `anthropic` SDK is the optional extra `answers`, absent from the default install and CI.
- Estimate for the held-out split, had it been run: $4.67 ($7.01 with a 1.5 margin); input counted as characters / 3, output assumed.

### Ticket 10: error analysis (merged, PR #24)

- `exhibit error-listing`, `record-error-labels`, `error-analysis` (each about 20 s from caches, `--extra dense`) write `docs/results/error-listing.md` and `docs/results/error-analysis.md`; labels are recorded in `golden/error_labels.jsonl`, the prose reading in `golden/error_notes.md`. `exhibit.errors.RECOMMENDED` is the config constant. The orchestrator regenerated the analysis and it was byte-identical.
- The recommended config fails 11 of 66 tuning queries. Causes: ranking 5 (a relevant chunk was in the reranker's 50 and ended below 10; two were demoted from dense ranks 2 and 5), right opinion but wrong passage 3 (dense ranks 71, 155, 170), golden-set error 3 (a top-10 chunk answers the query and is not a gold span), split across chunks 0, vocabulary mismatch 0, wrong opinion 0. Every failure retrieved the gold opinion.
- Labels: first pass claude-fable-5-2, separate reviewer claude-opus-5-5 (stands); they agreed on 10 of 11.
- Three missed holes, not added (golden set stays v3): two were never reviewed because the hole listing left out merged passages that hold a gold span; one the confirmation pass had rejected. Tuning recall would be 0.8636 to 0.8788 with them counted. A limitation for the README.
- Generic queries: 5 of 5 are hits on v3, 1 of 5 on mined spans only.

### Owner's spot check (2026-12-20)

The repo owner, who is not a lawyer, read all 20 items of `docs/spot-check-20.md` (drawn with a fixed seed from golden set v2; the same items are in v3) and said they look okay: **20 of 20 agreed**, reported in chat, the sheet itself was not filled in. The README (ticket 12) may say exactly this: "spot check of 20 items by the repo owner, a non-lawyer: 20 of 20 agreed". It is not a review of the golden set, which stays model-reviewed (ADR-0002), and nothing may call the set human-reviewed.

### Ticket 09: final results, the gate fallback, the red pull request (merged, PR #25)

- `docs/results/recommendation.md`: the rule (both wordings and why it was reworded), the recommended config and the tradeoffs. Committed before the held-out run (commit order checked by the orchestrator).
- `docs/results/held-out-ladder.md`, written by `exhibit report --split held-out --corpus <data>/opinions --cache-dir <data>/index` (default output `docs/results/<split>-ladder.md`). Scored once. 46 queries, mined gold spans only, recall@10 [95% interval] / recall within 10,000 characters: keyword 0.1957 [0.0870, 0.3261] / 0.1957; bge-small 0.3696 [0.2391, 0.5000] / 0.3696; dense FLP 0.4783 [0.3261, 0.6304] / 0.4783; hybrid 0.3696 [0.2391, 0.5217] / 0.3696; hybrid + reranker 0.5652 [0.4130, 0.6957] / 0.5652; **dense + reranker (recommended) 0.6522 [0.5000, 0.7826] / 0.6522**; dense + reranker 500: 0.4130 / 0.5000; 2000: 0.7391 [0.6087, 0.8696] / 0.6739.
- Comparable only with the tuning ladder's "mined gold spans only" column (0.3182, 0.4545, 0.5303, 0.3939, 0.6212, 0.6364, 0.4848, 0.7273). Same order of configs on both splits, no step in opposite directions. The recommended config is not the highest on held-out: 2000 is above it in both views, within noise. The recommendation does not change.
- Gate: the fallback was taken. Measured on a hosted runner (4 cores): 500 chunks embedded in 141.7 s, 100 reranker pairs in 76.5 s; projected 345 minutes on a full cache miss and 71 minutes to rescore, against limits of 90 and 30. `golden/gate_config.json` is `{"ci": keyword 1000, "recommended": dense FLP + reranker 1000}`. The required CI gate is unchanged (keyword, `golden/baseline.json`, recall@10 0.4018). The recommended config has `golden/baseline-recommended.json` (computed on MPS on this Mac: recall@10 0.7589, MRR@10 0.4526, nDCG@10 0.5264 over 112 queries), written by `exhibit baseline --gate recommended --corpus <data>/opinions --cache-dir <data>/index` and checked by `EXHIBIT_CORPUS=<data>/opinions EXHIBIT_CACHE=<data>/index HF_HOME=<data>/hf HF_HUB_OFFLINE=1 uv run --extra dense pytest -m recommended_gate -s` (about 8 s from caches). Nothing enforces the local gate, and its baseline is specific to MPS: the README must say both.
- **Red pull request: https://github.com/somen4898/exhibit/pull/26** (branch `ticket-09-gate-demo-red`, based on main; indexes only the first 300 characters of each chunk for keyword search). Failing run: https://github.com/somen4898/exhibit/actions/runs/50629963736/job/156226612502. The gate prints recall@10 0.4018 to 0.2589 and 26 flipped queries with category and ranks. **Leave it open, never merge it, never push to it.**
- All 112 queries are now cached for the 4 reranked configs (`rerank-e37da7c4effab6db.json`).
- Also fixed: `exhibit corpus-manifest` reproduces the committed manifest from golden set v3 (test with marker `data`); a flaky timing assertion in `tests/test_report.py`.

### Ticket 12: README (merged, PR #27)

- README rewritten for a five-minute reader; the old per-command detail moved to `docs/reference.md`. `tests/test_readme.py` fails when a number in a marked `<!-- numbers: file -->` block is not in the committed file it names (it cannot tell that a number in prose is attached to the right config). `golden/mining_funnel.txt` holds the funnel numbers.
- The worker followed the README in a fresh clone: cold for tests, the corpus fetch (8 min 45 s), the CI gate, the keyword row and the bge-small row; the other six rows from the shared caches.
- Eight quotes in `docs/research/` were corrected against their live pages; the 13 from the Find Case Law site were not fetched.

### Ticket 13: answer grading on local models (merged, PR #29; issue #28)

- `exhibit answers run|preflight|validate --local` uses `OllamaClient` (standard library, same shape as the SDK client) with `qwen3.5:9b` answering and `gemma3:12b` judging; thinking off, `num_ctx` 16384. The Claude path is byte-identical (cache keys, request bodies). A run now generates every answer before judging any (owner's decision), so the 18 GB Mac swaps models once per run instead of about 92 times.
- Held-out, 46 items, both criteria: keyword 42/45, config 45/45, gold 37/39, none 3/38. 17 errors, all the judge breaking its own output rules; cached and explained, not retried.
- Validation against blind `claude-opus-5-5` labels on 40 answers: faithfulness TPR 13/17, TNR 16/23; on answers that had passages the judge passed all 7 the labeller failed. So faithfulness (support by the handed passages) cannot rank retrieval configs; the write-up says so. Everything is committed under `docs/results/answers-local/`; a re-run makes no model call (checked by the orchestrator: zero calls, identical bytes).
- Found, not fixed: `answers` help still says "paid unless estimating"; `validation_report` has no handling for a malformed second judge response; `tests/test_readme.py` also matches digits inside model ids. Candidate glossary term: "local run".
- The runs took about 3 hours of model time on the Mac; a 12B judge on ten 1,000-character passages is about 40 s a call under memory pressure.

### State: all thirteen tickets are merged (2026-12-22)

- Open on purpose: pull request #26, the red gate demonstration. Never merge, close or push to it.
- Left: `/retro`. Optional, only if the owner asks: rewriting git history to remove an old attribution line from the project brief (destructive, needs a force-push).
- Prompts are in `.scratch/prompts/` on the main checkout (git-ignored).

## How to work

The build is run from Paradev. The repo is the Paradev project `exhibit` (project id `4b5a664b-6579-464c-9216-41ae16263c7b`).

- An **orchestrator** session (workspace "Exhibit orchestrator", on the project's own checkout) owns the ticket list. It writes no product code. It uses the `paradev:orchestrate` skill to start one worker per ticket, each in its own worktree workspace and branch, checks each worker's evidence, and merges.
- A **worker** implements one ticket with the `ponytail` and mattpocock `implement` skills (which drive `tdd` and `code-review`; workers that cannot invoke `implement` read `~/.claude/plugins/cache/claude-plugins-official/mattpocock-skills/1.3.1/skills/engineering/implement/SKILL.md`), opens a pull request that closes its issue, and does not merge.
- Work the frontier: a ticket is ready when every issue blocking it is closed. Tickets that touch different parts of the code may run in parallel in separate workspaces.
- **Merging:** the orchestrator may squash-merge a worker's pull request into `main` once it has itself run the tests on that branch and checked every acceptance criterion against real output. No force-pushes, no direct commits of product code to `main`.
- `/retro` after ticket 12.

## Things the next session should know

- The user is not a lawyer and not deeply technical. Explain in plain terms, make technical choices yourself, and bring them only decisions that are theirs: review work, money, and going public.
- The user decided the golden set is model-reviewed, not human-reviewed (ADR-0002, amended). Tickets 03, 08, 10 and 11 say they need the human reviewer; they don't. A model reviewer does that work in a separate pass, and its model id is recorded. Never write "human-reviewed" anywhere. Offer the user an optional spot check of 20 random items in ticket 03.
- Ticket 11: the owner declined the paid runs on 2026-12-20. Do not make any paid API call. Ticket 13 ran the layer on free local models instead.
- The triage labels were deliberately not created, so tickets carry no `ready-for-agent` label.
- The repo is public (owner's decision, 2026-12-20), before the README and results are finished. The README must not overclaim in the meantime.
- The Find Case Law site asks AI agents not to fetch from it. Not needed for this project; don't.
- Unmeasured risk: how long the gate takes on a GitHub hosted runner. Ticket 04 records it; ticket 09 decides the fallback if it is too slow.
