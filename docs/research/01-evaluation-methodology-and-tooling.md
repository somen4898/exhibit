# 01 — Evaluation methodology and tooling

Research date: 2026-12-19. Scope: how to measure a legal RAG retriever (and, separately, its generator) so a change can be *shown* to help, with minimal code. Every claim carries a source URL; anything not confirmed from a primary source is marked **UNVERIFIED**. Statements marked *(judgment)* are my recommendation, not a sourced fact.

---

## 1. Retrieval metrics: definitions and the passage-vs-chunk problem

### 1.1 Standard definitions (per query q, then averaged over queries)

Notation: `ranked` = system's top-k list, `R` = set of relevant items for q, `rel_i` = relevance of the item at rank i (binary 0/1 or graded 0..g).

| Metric | Formula | Notes |
|---|---|---|
| Precision@k | `|ranked[:k] ∩ R| / k` | relevant retrieved / retrieved (a gloss, not the page's words) — https://amenra.github.io/ranx/metrics/ |
| Recall@k | `|ranked[:k] ∩ R| / |R|` | relevant retrieved / all relevant (a gloss, not the page's words) — https://amenra.github.io/ranx/metrics/ |
| Hit rate@k (Success@k) | `1 if |ranked[:k] ∩ R| > 0 else 0` | Same as trec_eval `success` — https://amenra.github.io/ranx/metrics/ |
| MRR@k | `1 / rank of first relevant item in top k` (0 if none), mean over queries | https://amenra.github.io/ranx/metrics/ |
| nDCG@k (Järvelin, linear gain) | `DCG@k = Σ_{i=1..k} rel_i / log2(i+1)`; `nDCG@k = DCG@k / IDCG@k` (IDCG = DCG of the ideal ordering) | https://amenra.github.io/ranx/metrics/ |
| nDCG@k (Burges, exponential gain) | `DCG@k = Σ (2^rel_i − 1) / log2(i+1)` | ranx calls it `ndcg_burges` — https://amenra.github.io/ranx/metrics/ |

- With **binary** relevance both nDCG variants are identical (2^1−1 = 1). Graded relevance only changes nDCG; precision/recall/MRR/hit need a threshold to binarise. ir_measures exposes this as `P(rel=2)@10` (items with grade ≥ 2 count as relevant) — https://github.com/terrierteam/ir_measures.
- When each query has exactly **one** relevant passage, Recall@k == Hit@k and each query's recall is 0 or 1 *(judgment, follows from the formulas)*. That matters for the statistics in §4.
- BEIR's reported metrics are computed with `pytrec_eval` measures `ndcg_cut`, `map_cut`, `recall`, `P` at `k_values` default `[1, 3, 5, 10, 100, 1000]`; MRR, capped recall, hole and top-k accuracy are separate "custom" metrics — https://github.com/beir-cellar/beir/blob/main/beir/retrieval/evaluation.py. BEIR is *document-ID* based: a hit is an exact ID match, so it cannot score chunks of different sizes against the same label — https://www.trychroma.com/research/evaluating-chunking.

### 1.2 The crux: golden label is a passage, the system returns chunks

If the label is "chunk #17", changing chunk size changes the IDs and the golden set becomes meaningless. Fix: **label in the coordinate system of the source document, not the index.** Each golden item = `(doc_id, char_start, char_end)`; every chunk the pipeline produces carries `(doc_id, char_start, char_end)` too. Relevance is then computed from interval overlap, independent of chunker.

Prior art:

- **LegalBench-RAG** (legal, closest to this project). Ground truth is a list of `(file_path, [start, end])` character spans per query; "each span is a range of characters in the original corpus", and a query can have several non-adjacent spans — https://arxiv.org/html/2408.10343v1. Its code scores **character-level** overlap:
  - `recall = Σ overlap(gt_span, retrieved_span) / Σ len(gt_span)`
  - `precision = Σ overlap(retrieved_span, gt_span) / Σ len(retrieved_span)`
  - Overlap is `max(0, min(end_a, end_b) − max(start_a, start_b))` on the same file — https://github.com/zeroentropy-cc/legalbenchrag/blob/main/legalbenchrag/benchmark_types.py (the repo now resolves to `zeroentropy-ai/legalbenchrag`; last push 2025-05-30).
  - Caveat in its code: if two retrieved chunks overlap the same gold characters, recall double-counts them (no union is taken on the retrieved side) — read from the same file *(judgment: a bug to avoid; take the union of retrieved intervals first)*.
  - Setup: 6,858 human-annotated query/answer pairs over ~79M chars (abstract) — https://arxiv.org/abs/2408.10343; datasets ContractNLI, CUAD, MAUD, PrivacyQA; naive 500-char fixed chunks vs RecursiveCharacterTextSplitter; k ∈ {1,2,4,…,64}; text-embedding-3-large; Cohere rerank-english-v3.0 (which *hurt* in their runs). Paper text is internally inconsistent on totals (6,858 vs 6,889) — https://arxiv.org/html/2408.10343v1. Note: these are contracts/privacy policies, not case filings.
- **Chroma "Evaluating Chunking Strategies"**: token-level metrics. With `t_e` = tokens of relevant excerpts and `t_r` = tokens of retrieved chunks: Recall = `|t_e ∩ t_r| / |t_e|`, Precision = `|t_e ∩ t_r| / |t_r|` (denominator counts redundant tokens), plus IoU and Precision_Ω (precision if every chunk touching an excerpt were retrieved). Rationale: document-ID benchmarks like BEIR/MTEB "cannot see" chunk boundaries; token-level scoring lets small chunks show higher precision and large chunks higher recall — https://www.trychroma.com/research/evaluating-chunking (formulas reconstructed from prose; exact notation **UNVERIFIED** because the page's equations did not render).
- **Ragas** offers ID-based and string-similarity (Levenshtein, needs `rapidfuzz`) non-LLM context precision/recall — https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/ — neither handles character spans.

**Why chunk size can't be compared on plain recall@k:** with k fixed, a 2,000-char chunk covers 4× the text of a 500-char chunk, so recall@10 rises almost for free while the generator receives 4× more noise *(judgment; the effect is what Chroma's token-level precision is designed to expose — https://www.trychroma.com/research/evaluating-chunking)*.

### 1.3 Recommended relevance rule *(judgment)*

1. Golden item: `{doc_id, start, end}` (one or more spans per query), stored in the dataset file.
2. Chunk is **relevant** if it overlaps any gold span on the same doc by ≥ `min(50% of the gold span, 50% of the chunk)` chars — or, simpler, by any overlap ≥ N chars (pick one and freeze it in the dataset README). This gives binary rel for recall@k / hit@k / MRR / nDCG with ranx-identical formulas.
3. Report two chunk-size-aware numbers alongside:
   - **span-recall@k** (LegalBench-RAG style, but union retrieved intervals first): fraction of gold characters covered by the top-k chunks.
   - **retrieved chars@k** (or span-precision@k): context cost. Alternatively compare configs at a **fixed character budget** (take chunks in rank order until 4,000 chars) so chunk size is not rewarded for being big.
4. Graded nDCG only if the human reviewers actually assign grades (e.g., 2 = controlling passage, 1 = supporting). Otherwise use binary and say so.
5. Collapse duplicates: if three chunks hit the same gold span, recall counts it once; MRR uses the first.

---

## 2. Libraries for IR metrics

| Library | Latest (PyPI) | Last activity | Runtime deps | Verdict |
|---|---|---|---|---|
| **ranx** | 0.3.21 (2025-08-07) | repo push 2026-12-12 | numpy, **numba**, pandas, scipy, tabulate, tqdm, ir-datasets, rich, orjson, lz4, cbor2, **seaborn**, fastparquet | Best features (metrics + `compare` with significance tests + fusion). Heavy install (numba/LLVM, seaborn). — https://pypi.org/pypi/ranx/json, https://github.com/AmenRa/ranx |
| **pytrec-eval-terrier** | 0.5.11 (2026-10-16) | repo push 2026-10-16 | numpy, scipy; C extension wrapping trec_eval | Reference-grade numbers, used by BEIR. Original `pytrec_eval` 0.5 is from 2020 and unmaintained — https://pypi.org/pypi/pytrec-eval-terrier/json, https://pypi.org/pypi/pytrec_eval/json, https://github.com/cvangysel/pytrec_eval |
| **ir-measures** | 0.4.3 (2025-11-25) | repo push 2026-10-27 | pytrec-eval-terrier (+ optional ranx, trectools…) | Nice unified naming (`nDCG@10`, `P(rel=2)@5`, `RR`), `calc_aggregate` / `iter_calc` per-query; no significance testing in README — https://github.com/terrierteam/ir_measures, https://pypi.org/pypi/ir-measures/json |
| **Hand-rolled** | — | — | stdlib only | recall/precision/hit/MRR/nDCG are ~40 lines; span overlap must be custom anyway (no library does char-span relevance). |

ranx API facts: metric strings like `"recall@10"`, `"mrr"`, `"ndcg@10"`, `"hit_rate@10"`; `compare(qrels, runs, metrics, stat_test="student", n_permutations=1000, max_p=0.01, random_seed=42, ...)`, with `stat_test` ∈ `"fisher"` (randomization), `"student"` (paired t), `"Tukey"` (HSD) — https://github.com/AmenRa/ranx/blob/master/ranx/meta/compare.py, https://amenra.github.io/ranx/metrics/.

**Recommendation *(judgment)*:** hand-roll metrics in one module (stdlib), because the span→relevance step is custom and the formulas are tiny. Add a single test that cross-checks the hand-rolled numbers against `ranx` or `ir-measures` on a toy qrels/run — put that library in a dev-only extra so the runtime stays dependency-free. Tests through the public `evaluate()` function, not restating the formula.

---

## 3. Generation metrics (faithfulness, answer relevance)

### 3.1 Ragas (current: 0.4.4, released 2026-11-14; repo moved to `vibrantlabsai/ragas`)
Sources: https://pypi.org/pypi/ragas/json, https://github.com/vibrantlabsai/ragas.

- **API change:** recommended API is `from ragas.metrics.collections import Faithfulness` etc., scored with `await scorer.ascore(...)` / `scorer.score(...)` → `result.value`. The old `from ragas.metrics import ...` + `SingleTurnSample` + `single_turn_ascore` is "deprecated in version 0.4 and removed in version 1.0" — https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/
- **Faithfulness** = supported claims in response / total claims in response. Inputs: `user_input`, `response`, `retrieved_contexts`. Needs an LLM (claim extraction + verification). Variant `FaithfulnesswithHHEM` uses Vectara HHEM-2.1-Open classifier for verification — same URL.
- **Answer relevancy** (`AnswerRelevancy`, legacy `ResponseRelevancy`): LLM generates N questions from the response (N = `strictness`, default 3); score = mean cosine(embedding(question_i), embedding(user_input)). Needs **LLM + embeddings**. Not a correctness metric; can be negative in principle — https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/answer_relevance/
- **Context precision**: `Σ_k (Precision@k × v_k) / (# relevant in top K)` — i.e., average precision over the retrieved list. Variants: `ContextPrecision` (LLM, with reference), `ContextUtilization` (LLM, vs response), `NonLLMContextPrecisionWithReference` (Levenshtein), `IDBasedContextPrecision` — https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/
- **Context recall**: LLM variant = reference claims attributable to retrieved context / total reference claims (`ContextRecall`, inputs `user_input`, `retrieved_contexts`, `reference`); `NonLLMContextRecall`; `IDBasedContextRecall` — https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_recall/
- **Claude as judge:** `llm_factory("<model>", provider="anthropic", client=Anthropic(...))` — https://github.com/vibrantlabsai/ragas/blob/main/docs/getstarted/evals.md (via Context7). Embeddings for answer relevancy still need a separate provider.
- **Weight:** runtime deps include `datasets`, `langchain`, `langchain-core`, `langchain-community`, `langchain_openai`, `openai`, `instructor`, `tiktoken`, `networkx`, `scikit-network`, `diskcache`, `pillow` … — https://pypi.org/pypi/ragas/json. That is far from "minimal".

### 3.2 DeepEval (current: 4.3.7, 2026-12-01)
- `FaithfulnessMetric`: truthful claims / total claims, where a claim counts as truthful unless it *contradicts* the retrieval context (more lenient than Ragas's "supported"). Params `threshold` (default 0.5), `model`, `include_reason`, `truths_extraction_limit`. Test case fields: `input`, `actual_output`, `retrieval_context`. Sibling metrics: `AnswerRelevancyMetric`, `ContextualPrecisionMetric`, `ContextualRecallMetric`, `ContextualRelevancyMetric` — https://deepeval.com/docs/metrics-faithfulness
- Claude judge: `from deepeval.models import AnthropicModel; AnthropicModel(model=..., temperature=0)` — https://deepeval.com/integrations/models/anthropic
- Weight: pulls `pytest` plugins (xdist, rerunfailures, repeat, asyncio), `opentelemetry-*`, `grpcio`, `posthog`, `openai`, `confident-trace` … — https://pypi.org/pypi/deepeval/json. `posthog` suggests telemetry; opt-out mechanism **UNVERIFIED**.

### 3.3 Do they need an LLM judge? Cost and determinism
- Faithfulness, answer relevancy, and LLM context precision/recall all require an LLM judge (sources above). Only ID/string-based context metrics don't.
- Judges are stochastic and model-version-dependent *(judgment)*: cache judge outputs keyed by `sha256(prompt + model_id)`, pin the model ID, and never put judge scores in the CI gate.
- **Claude API cost (per MTok, input/output)** — https://platform.claude.com/docs/en/about-claude/pricing: Haiku 5.5 $0.10/$0.50 (prompts ≤100k), Sonnet 5.5 $2/$10, Opus 5.5 $4/$20; Batch API −50%; cache hits 0.05×–0.1× input. No free tier; Max/Ultra/Team plans include monthly API credits (same page).
- Rough estimate *(judgment; assumes ~3k input + ~500 output tokens per judge call, 2 calls per query, 100 queries ⇒ ~600k in / 100k out)*: Haiku 5.5 ≈ $0.11/run, Sonnet 5.5 ≈ $2.20/run, halved with Batch. Per-config generation eval × 3 configs ≈ $0.35 (Haiku) to $6.60 (Sonnet).
- **Free alternative:** run the judge prompts through the Claude Code subscription (`claude -p` headless) locally, outside CI. Whether that is within subscription terms for batch evaluation is **UNVERIFIED**.

### 3.4 Minimal alternative *(judgment)*
A single hand-written judge, using the `anthropic` SDK only:
1. **Faithfulness**: one call returning JSON `{claims:[{text, supported: bool, evidence_chunk_id}]}`; score = supported/total. Requiring an evidence chunk ID makes failures inspectable.
2. **Answer relevance**: one call returning a 1–5 rubric score + reason against the question (skip the embedding trick → no embedding provider).
3. Validate the judge on ~20 hand-labelled answers before trusting it (report agreement). Keep these numbers in a separate "generation" table, never mixed with retrieval metrics.

---

## 4. Statistical rigor: is a 1-point recall@10 drop real?

- **What the noise is.** If retrieval is deterministic, rerunning gives the *same* number; there is no run-to-run noise. The uncertainty is *sampling of queries*: would a different 100 legal questions give the same verdict? Voorhees & Buckley quantified exactly this "topic set size" error, and showed error rates fall as topics increase — https://www.nist.gov/publications/effect-topic-set-size-retrieval-experiment-error. Even at 50 topics, statistically significant differences can be wrong — https://dl.acm.org/doi/10.1145/1571941.1572138.
- **Size of 1 point at n=100.** With one gold passage per query, recall@10 per query ∈ {0,1}, so 1 point = **one query** flipping net *(judgment, arithmetic)*. Example: if 3 queries go 1→0 and 2 go 0→1, the paired differences have sd ≈ √(5/100) ≈ 0.22, SE ≈ 0.022, so a 95% CI on the change is roughly ±4.4 points. A 1-point move is not statistically distinguishable from zero at this n.
- **Which test.** Smucker, Allan & Carterette (CIKM 2007) found "little practical difference between the randomization, bootstrap, and t tests" on TREC data and recommended against Wilcoxon and sign tests — https://dl.acm.org/doi/10.1145/1321440.1321528 (PDF: https://maroo.cs.umass.edu/getpdf.php?id=744). Agreement between tests decreases as topic count drops — https://dl.acm.org/doi/10.1145/1571941.1572050. Urbano et al. (SIGIR 2019) is the large simulation study of Type I/II/III errors for t, Wilcoxon, sign, bootstrap, permutation — https://arxiv.org/abs/1905.11096; its specific recommendation is **UNVERIFIED** (not in the abstract).
- **ranx:** `compare(..., stat_test="fisher"|"student"|"Tukey", n_permutations=1000, max_p=0.01, random_seed=42)` — https://github.com/AmenRa/ranx/blob/master/ranx/meta/compare.py. A paired randomization test is ~15 lines of stdlib (`random.Random(seed)`, randomly swap each query's pair of scores, count |mean diff| ≥ observed) *(judgment)*.
- **Per-query win/loss** is the most useful artefact for a reviewer: list queries that went 1→0 and 0→1 with their category *(judgment)*.

### Recommended gate definition *(judgment)*
- Gate = **deterministic tripwire**, as the spec says: fail if `recall@10(PR) < recall@10(baseline) − 0.01`. It is not flaky provided the pipeline is deterministic: pinned model versions, cached/committed embeddings, stable sort with tie-break on chunk ID, BM25 with fixed params, no ANN approximation (exact cosine over ~thousands of chunks is cheap), fixed seeds.
- Print, but do not gate on: per-category deltas, the list of flipped queries, and a paired randomization p-value + bootstrap CI. Be honest in the write-up that the 1-point threshold is a regression tripwire, not a significance claim.
- Optionally also fail if any single category's recall@10 drops by more than X (categories have ~20 queries each, so X must be large, e.g. 10 pts = 2 queries).

---

## 5. CI regression pattern

Pattern *(judgment; no single canonical prior-art repo found — the ranx/BEIR/LegalBench-RAG projects publish metrics but do not ship a CI gate)*:

```
eval/baseline.json      # committed: {config_hash, dataset_version, metrics:{overall:{...}, by_category:{...}}, per_query:{qid: {...}}}
tests/test_regression.py
  def test_recall_at_10_not_regressed():
      cur = evaluate(load_config(), load_dataset())
      base = json.load(open("eval/baseline.json"))
      assert base["dataset_version"] == cur["dataset_version"]
      assert cur["overall"]["recall@10"] >= base["overall"]["recall@10"] - 0.01, diff_report(cur, base)
```

- Baseline is updated only by an explicit command (`make baseline`) committed in the PR, so a reviewer sees the metric change in the diff.
- **No paid API calls in CI.** Use a local embedding model and local reranker, or commit precomputed embeddings (`.npy` keyed by model+chunker hash). Generation/judge eval runs locally or on a manual workflow.
- **GitHub Actions cache** (if embeddings/models are cached rather than committed): 10 GB per repo by default; entries unused for 7 days are evicted; caches are immutable per key (change the key to update); PR runs can restore from the base branch, but caches *created* by a PR run are scoped to that PR's merge ref — https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching. Key the cache on `hashFiles('corpus/**', 'config/*.toml')` + model ID.
- **Demonstrating the gate:** a branch/PR that deliberately degrades retrieval (e.g., chunk size 64 chars, or dense-only with a tiny model) must show a red check; keep the PR link in the report.

---

## 6. Golden set construction

- **Human-annotated beats one-shot LLM.** LegalBench-RAG's labels are "entirely human-annotated by legal experts" — https://arxiv.org/abs/2408.10343. Evidence on LLM-synthetic sets is mixed: Rahmani et al. (SIGIR 2024) did not see clear self-preference bias — https://arxiv.org/abs/2405.07767 — but the CIKM 2025 follow-up found LLM-generated queries are longer, LLM labels are more generous, and LLM-based systems get overestimated on synthetic collections — https://arxiv.org/abs/2506.10301.
- **If an LLM drafts candidates, filter like Chroma did:** reject any excerpt not found verbatim in the corpus; dedupe near-identical queries by embedding similarity; drop queries with low similarity to their excerpt — https://www.trychroma.com/research/evaluating-chunking. Then a human accepts, edits, or rejects every item, and rewrites queries in a lawyer's phrasing (avoids queries that copy the passage's words, which favour BM25) *(judgment)*.
- **Mining from filings** *(judgment)*: start from a passage a filing actually relies on (a cited holding, a statute quoted in a motion, a procedural rule invoked, a fact recited in a complaint), then write the question a lawyer would ask that the passage answers. The passage's offsets become the gold span.
- **Categories (~20–25 each for ~100 total)** *(judgment)*: precedent lookup (holding/standard from a case), statute/rule lookup, procedural (deadlines, posture, motions), fact-pattern (what happened / who did what in this matter), plus optionally "no-answer" queries to catch hallucination downstream. Report every metric per category; small cells are noisy (see §4).
- **Schema (one JSON object per line)** *(judgment)*: `{id, query, category, gold:[{doc_id, start, end, grade}], notes, annotator, reviewed_by, created}`; plus a corpus manifest with `sha256` per document so offsets can't silently drift.
- **Versioning** *(judgment)*: ~100 lines of JSONL is a few hundred KB → plain git, with a `dataset_version` field checked by the gate. DVC adds a tool and remote storage for no gain at this size; HF Datasets only if you want to publish it. Large source PDFs/text can live outside git with checksums in the manifest.
- **Overfitting guard** *(judgment)*: tuning against the same 100 queries you report on inflates results; hold out ~20% as a test split touched only for the final table.

---

## Recommendations for a minimal build

- Runtime deps: stdlib + whatever the retriever itself needs (`rank-bm25` or hand-rolled BM25, one local embedding model, optional local cross-encoder). Metrics, span overlap, randomization test, bootstrap: hand-rolled, stdlib.
- Label in character offsets `(doc_id, start, end)`; every chunk carries offsets; relevance = interval overlap rule frozen in the dataset README.
- Report per config and per category: recall@10, hit@10, MRR@10, nDCG@10, span-recall@10, retrieved chars@10. Also compare at a fixed character budget for the chunk-size experiment.
- Dev-only: `ranx` or `ir-measures` in one cross-check test.
- CI gate: pytest vs committed `baseline.json`, fail on recall@10 drop > 1.0 pt; print flipped queries + p-value; no network/API in CI.
- Generation eval: separate script, hand-written Claude judge (faithfulness with evidence IDs, 1–5 answer relevance), cached outputs, Haiku 5.5 by default (~$0.11/run est.), run locally, separate table.
- Deliverables: results table, recommendation with tradeoff (recall vs context cost/latency), red-CI screenshot/link on a deliberately bad PR, top-5 failing queries each with category, rank of gold, and failure cause (vocabulary mismatch, span split across chunks, wrong document, etc.).

## Open decisions for the human

1. Corpus source and licence for "real filings" (public dockets? which jurisdiction/practice area?) — determines categories.
2. Who reviews the golden set (you alone, or a legal reviewer)? Is a single-annotator set acceptable for the portfolio claim?
3. Relevance rule: any-overlap vs ≥50% overlap; binary vs graded (needs reviewer grades).
4. Primary chunk-size comparison: recall@k at fixed k, or at a fixed character budget (recommended to show both).
5. Embedding/reranker: fully local (free, deterministic in CI) vs API models (better quality, per-use cost, must be cached/committed).
6. Generation judge: Claude API (pay per run, est. $0.11–$2.20) vs subscription via `claude -p` (free, terms UNVERIFIED) vs skip generation metrics in v1.
7. Hold-out split: accept ~80 dev / ~20 test, which makes per-category test numbers very small?
8. Should the CI gate also check per-category floors, or overall recall@10 only (as spec'd)?
