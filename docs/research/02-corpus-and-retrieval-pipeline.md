# 02 — Corpus and retrieval pipeline

Researched 2026-12-19. Every claim links to the source that owns it. **UNVERIFIED** means no primary source was found or checked; *(judgment)* marks a recommendation, not a fact. Some numbers were measured by us on 2026-12-19 against the live files. Those are marked **[measured]**, with the command shape given so they can be re-run.

Companion to `01-evaluation-methodology-and-tooling.md` (metrics, span-overlap relevance rule, CI gate, golden-set schema). This file does not repeat that material.

---

## 1. Public legal corpora

| Corpus | What it is | Size | Licence | Download | Query→span labels? |
|---|---|---|---|---|---|
| **Caselaw Access Project (CAP)** | Scanned US state and federal reporters (Harvard LIL) | "nearly 7 million U.S. state and federal court decisions" ([LawNext guest post](https://www.lawnext.com/2024/03/guest-post-the-caselaw-access-project-then-now-tomorrow.html)) | Restrictions expired March 2024. The data "can now be fully released without restriction on access or use" ([LIL blog](https://lil.law.harvard.edu/blog/2024/03/26/transitions-for-the-caselaw-access-project/)). No formal licence file was found on static.case.law. Calling it CC0 comes from a third party ([stare.pub](https://stare.pub/about/)), so that label is **UNVERIFIED**. | Static files at https://static.case.law/: one directory per reporter, one per volume (`/f3d/800/`), each holding `CasesMetadata.json`, `VolumeMetadata.json`, `cases/*.json`, `html/*.html` and `case-pdfs/`, plus a per-volume `.zip`/`.tar` ([index](https://static.case.law/), [us/1](https://static.case.law/us/1/)). The CAP API and search were retired in 2024 and moved to CourtListener ([LIL blog](https://lil.law.harvard.edu/blog/2024/03/26/transitions-for-the-caselaw-access-project/)). | No query labels. It does have **citation graph metadata**: each case has `cites_to[]` with `cite`, `case_ids`, `pin_cites[{page, parenthetical}]`, `weight` [measured, `static.case.law/f3d/1/CasesMetadata.json`]. |
| **CourtListener** (Free Law Project) | Opinions (includes all CAP cases), dockets, RECAP/PACER filings, citation map | Opinions bulk CSV `opinions-2026-09-30.csv.bz2` = **55.3 GB compressed**. Dockets = 5.1 GB. Citation map = 0.53 GB [measured: S3 listing of `com-courtlistener-storage/bulk-data/`]. | The bulk files are "free of known copyright restrictions" under a Public Domain Mark ([bulk data wiki](https://wiki.free.law/c/courtlistener/help/api/bulk-data/bulk-legal-data)). | Quarterly CSV snapshots on S3, `us-west-2` ([wiki](https://wiki.free.law/c/courtlistener/help/api/bulk-data/bulk-legal-data)). The REST v4 API needs a token and is limited to **5/min, 50/hour, 125/day** for normal users ([API overview](https://wiki.free.law/c/courtlistener/help/api/rest/v4/overview)). | None. The citation map gives opinion→opinion edges only. |
| **LegalBench-RAG** | A retrieval benchmark built over 4 contract and policy datasets | 714 docs, 79.7M chars, about 6.9k queries. Per dataset: ContractNLI 95 docs / 977 q; CUAD 462 / 4,042; MAUD 150 / 1,676; PrivacyQA 7 / 194. **Mini**: 72 docs, 8.68M chars, 194 q per dataset = 776 ([paper HTML, Tables 1–2](https://arxiv.org/html/2408.10343)). The abstract says 6,858 pairs and the tables say 6,889 ([abstract](https://arxiv.org/abs/2408.10343)). | Code is MIT ([repo](https://github.com/ZeroEntropy-AI/legalbenchrag)). The data inherits upstream terms, and the README says you must "agree to the usage policies of ContractNLI, CUAD, MAUD, and PrivacyQA" ([README](https://github.com/ZeroEntropy-AI/legalbenchrag)). | Dropbox folder linked from the README. Layout is `data/corpus/**.txt` + `data/benchmarks/*.json` ([README](https://github.com/ZeroEntropy-AI/legalbenchrag)). | **Yes, with character spans.** Schema: `{"tests":[{"query", "snippets":[{"file_path", "span":[start,end]}], "tags"}]}` ([benchmark_types.py](https://github.com/ZeroEntropy-AI/legalbenchrag/blob/master/legalbenchrag/benchmark_types.py)). "Mini" is implemented as `MAX_TESTS_PER_BENCHMARK = 194` ([benchmark.py](https://github.com/ZeroEntropy-AI/legalbenchrag/blob/master/legalbenchrag/benchmark.py)). |
| **CUAD** | Commercial contracts with clause annotations | 510 contracts, 41 clause types, 13k+ labels ([Atticus](https://www.atticusprojectai.org/cuad)) | CC BY 4.0 ([Atticus](https://www.atticusprojectai.org/cuad)) | [GitHub](https://github.com/TheAtticusProject/cuad), [HF](https://huggingface.co/datasets/theatticusproject/cuad) | Clause spans, framed as extractive QA rather than retrieval queries. |
| **ContractNLI** | NDAs with 17 fixed hypotheses and evidence spans | 607 NDAs ([site](https://stanfordnlp.github.io/contract-nli/)) | CC BY 4.0, plus Hitachi download terms ([site](https://stanfordnlp.github.io/contract-nli/)) | `contract-nli.zip` from the site | Evidence spans (sentence or list item). |
| **MAUD** | Merger agreements, ABA deal-points study | 39k+ examples, 47k+ annotations ([arXiv](https://arxiv.org/abs/2301.00876)) | The paper is CC BY 4.0. The dataset licence is **UNVERIFIED** ([repo](https://github.com/TheAtticusProject/maud) shows none). | GitHub `data.zip` / Google Drive ([repo](https://github.com/TheAtticusProject/maud)) | Span-based multiple-choice QA. |
| **COLIEE Task 1** | Case-to-case retrieval, Federal Court of **Canada** | Train: 7,130-case pool, about 4.1 noticed cases per query. Test: 400 queries / 1,470 candidates ([COLIEE 2025 overview via search](https://dl.acm.org/doi/10.1145/3769126.3785016)) | Requires a signed memorandum, per past practice. The 2025 terms are **UNVERIFIED** (`coliee.org/application` returns 404). | coliee.org | Document-level only. Not US, and not redistributable. |
| **Pile of Law** | 291 GB pretraining corpus with about 50 subsets (CourtListener opinions and dockets, contracts, CFR…) | 44 GB `.jsonl.xz` ([HF card](https://huggingface.co/datasets/pile-of-law/pile-of-law)) | **CC BY-NC-SA 4.0**. Asks users not to re-host data in a search-indexable way ([HF card](https://huggingface.co/datasets/pile-of-law/pile-of-law)). | HF | None. |
| **LePaRD** | US federal citations to precedent: quote + citing context, built from CAP | About 21.9M rows ([HF](https://huggingface.co/datasets/rmahari/LePaRD)). ACL 2024 ([paper](https://aclanthology.org/2024.acl-long.532/)). | **CC BY-NC-SA 4.0** ([HF](https://huggingface.co/datasets/rmahari/LePaRD)) | HF CSV | Passage-level: (`destination_context` → `quote`, `passage_id`, `source_cite`). Quotes are text, not char offsets. |
| **CLERC** | Case-law retrieval and analysis generation (JHU) | About 106k rows, 28 GB ([HF](https://huggingface.co/datasets/jhu-clsp/CLERC)). Zero-shot IR reaches only 48.3% recall@1000 ([arXiv](https://arxiv.org/abs/2406.17186)). | Not listed on the HF card (**UNVERIFIED**) | HF | Query → 1 positive + 20 negative passages. |
| **Bar Exam QA** (Stanford RegLab) | 1,195 MBE questions → gold passages | About 900k passages from caselaw and secondary sources ([HF](https://huggingface.co/datasets/reglab/barexam_qa)) | CC BY-SA 4.0 ([HF](https://huggingface.co/datasets/reglab/barexam_qa)) | HF (loading script; the viewer is broken) | Gold passage ID, annotated by a law student. |
| **Legal RAG Bench** (Isaacus) | 100 hand-written criminal-law questions | 4,876 passages, Victorian (AU) Criminal Charge Book ([arXiv](https://arxiv.org/abs/2603.01710)) | Dataset licence **UNVERIFIED** | per paper | Supporting passages plus reference answers. Not US. |

**What we did not find:** a public US *court filings* dataset (motions, briefs) that has query labels. RECAP filings exist in CourtListener, but there are no RECAP-document bulk files (only dockets) ([wiki](https://wiki.free.law/c/courtlistener/help/api/bulk-data/bulk-legal-data)), and 125 API calls a day makes scraping thousands of filings impractical ([API overview](https://wiki.free.law/c/courtlistener/help/api/rest/v4/overview)).

### Recommended slice *(judgment, with measured sizes)*

**CAP federal appellate opinions, built around a citation graph.**

1. **Query side (the "firm's own filings"):** about 100–150 citing opinions from a few consecutive F.3d volumes. For scale, volumes 800–809 hold **1,221 opinions from 2015-01 to 2016-03, 40.5M chars, median 25.8k chars, p90 65.5k, max 311k**. 7th, 9th and 5th Cir. are the largest courts in that range [measured: `CasesMetadata.json` × 10 volumes, `analysis.char_count`].
2. **Corpus side (the "case files" the assistant searches):** the precedent those opinions cite, resolved through `cites_to[].cite`. This works directly because CAP file names are `<reporter>/<volume>/cases/<first_page:04d>-<nn>.json`. For example, `480 U.S. 421` resolves to `static.case.law/us/480/cases/0421-01.json` [measured]. Two volumes (245 opinions) produce 5,677 resolvable case citations: F.3d 2,929, U.S. 1,369, F.2d 659. **89% of them carry a pin-cite page** [measured]. Sample about 100 query opinions and cap the corpus at about 2,000–3,000 cited opinions, plus some uncited same-era opinions as distractors.
3. **Pin cite → char span:** CAP HTML marks page breaks as `<a class="page-label" data-label="422">` [measured: `static.case.law/us/480/html/0421-01.html`]. A pin cite to page 448 therefore maps to a char window in the cited case. A quoted phrase in the citing opinion narrows that window to an exact span by string match. This is the same signal LePaRD mined at scale ([LePaRD](https://aclanthology.org/2024.acl-long.532/)).

**Why this slice:** "missed precedent" is the use case in the brief, and this slice tests exactly that. The source is legally clean (released "without restriction", [LIL](https://lil.law.harvard.edu/blog/2024/03/26/transitions-for-the-caselaw-access-project/)). Downloads are per-volume (F.3d vol 1 zip = 6.8 MB [measured]) instead of a 55 GB CourtListener dump. Gold spans can be mined deterministically from real judicial citations, and a human then reviews them.

**Size warning:** about 2,500 opinions × about 30k chars ≈ 75M chars, roughly 19M tokens at ~4 chars/token (heuristic, **UNVERIFIED** for this text). That is roughly 40k chunks of 2k chars. "Index in minutes" holds for BM25, but it is **UNVERIFIED** for dense embedding on an M3 Pro, and needs a benchmark. Fallback: cap at about 1,000 corpus docs, or drop U.S. Reports, which have the longest opinions (Cardoza-Fonseca alone is 103k chars [measured]).

**Alternative:** LegalBench-RAG-mini (72 docs, 8.7M chars, 776 human-labelled span queries). It is ready on day one, but it is **contracts and privacy policies, not case law** ([paper](https://arxiv.org/html/2408.10343)), so it misses the "precedent" framing.

---

## 2. Seed the golden set from a benchmark, or mine from scratch?

| | Seed from LegalBench-RAG | Mine from the CAP citation graph (recommended) |
|---|---|---|
| Labels | Expert-annotated char spans, ready to use ([abstract](https://arxiv.org/abs/2408.10343)) | Pin cite and quote give a *candidate* span. A human accepts or edits every one. |
| Domain fit | Contracts and NDAs. Weak fit for "precedent" | Precedent retrieval, which is the malpractice risk in the brief |
| Portfolio claim | "Subset of a public benchmark", which is honest but not "mined from real filings" | "Mined from real judicial citations, reviewed by a human" matches the brief's wording |
| Query realism | The generator script uses an LLM, and regenerating it won't reproduce the published set ([README](https://github.com/ZeroEntropy-AI/legalbenchrag)). Query style looks templated (**UNVERIFIED**: not inspected; the Dropbox data was not downloaded). | The citing opinion's sentence before the cite is a real lawyer-written proposition. A human rewrites it as a question so it doesn't leak words to BM25. See 01 §6. |
| Effort | Near zero | One mining script (eyecite plus a quote matcher) and about 100 human reviews |
| Contamination risk | Public benchmark, so it may be in embedding and reranker training sets (**UNVERIFIED**) | The pairs are new, though the CAP text itself is surely in pretraining corpora |

*(judgment)* Mine from CAP for the 100-pair gated set. Optionally, run LegalBench-RAG-mini once as an **external sanity check** of the same pipeline. That shows the harness works on a published benchmark and costs only a loader. Don't mix the two into one gated number.

Tooling for mining: **eyecite** (BSD-2, Free Law Project) extracts full, short, *id.* and *supra* citations with `get_citations()`, groups them with `resolve_citations()`, and has `clean_text()` for PDF artefacts. CourtListener and CAP both use it ([repo](https://github.com/freelawproject/eyecite); v2.7.8 on PyPI [measured]). CAP's `cites_to` already gives cite, case_ids and pin pages, so eyecite is only needed to find *where* in the citing text each citation sits.

---

## 3. Retrieval pipeline components

Versions are from PyPI on 2026-12-19 [measured: `pypi.org/pypi/<pkg>/json`].

### 3.1 BM25

| Option | Version | Deps | Notes |
|---|---|---|---|
| **bm25s** | 0.3.17 (2026-11-27), MIT | NumPy only. Optional PyStemmer and numba | README benchmarks claim large speedups over rank-bm25, e.g. NFCorpus 1196 vs 225 q/s and ArguAna 574 vs 2 q/s. Supports a stemmer, `save()` / `load(mmap=True)` ([repo](https://github.com/xhluca/bm25s)). |
| rank-bm25 | 0.2.2, **last release 2022-02-16**, Apache-2.0 | NumPy | Slow pure-Python scoring (see bm25s numbers above). Unmaintained. |
| **SQLite FTS5** | Built into Python's `sqlite3`. The local build reports SQLite 3.54.1 with `ENABLE_FTS5` [measured] | **zero** | Built-in `bm25()` with k1=1.2 and b=0.75 **hard-coded**, column weights only. Returns negated scores. Tokenizers: unicode61, porter, trigram, ascii ([sqlite.org](https://www.sqlite.org/fts5.html)). |
| tantivy (py) | 0.27.0, Python ≥3.11 | Rust wheel | Full search engine. Overkill at this size *(judgment)*. |

*(judgment)* **bm25s + PyStemmer.** It runs in memory, needs only NumPy, and tokenization and k1/b are under our control. FTS5 is the zero-dependency fallback, but fixed k1/b and its query syntax are a poor fit for a tuning experiment. Legal tokens such as "§ 1983", "12(b)(6)" and "F.3d" need a custom token pattern under any engine (§5).

### 3.2 Embeddings

**Local** (free, deterministic in CI). sentence-transformers **6.3.0** (2026-11-11, Python ≥3.10) picks the first available device among `cuda`, `mps`, … `cpu` automatically, so Apple Silicon MPS works with no flag ([ST v6.3.0 efficiency docs via Context7](https://github.com/huggingface/sentence-transformers/blob/v6.3.0/docs/sentence_transformer/usage/efficiency.rst)). The ST install page asks for PyTorch 2.2+ and transformers v5+ ([install](https://sbert.net/docs/installation.html)). torch is 2.16.0, Python ≥3.11 [measured].

| Model | Dim / max len / size | Licence | Notes |
|---|---|---|---|
| `BAAI/bge-small-en-v1.5` | 384 / 512 / 33.4M | MIT | Query prefix "Represent this sentence for searching relevant passages:" ([HF](https://huggingface.co/BAAI/bge-small-en-v1.5)). Fastest baseline. |
| `nomic-ai/nomic-embed-text-v1.5` | 768 (Matryoshka down to 64) / **8192** / 0.1B | Apache-2.0 | Needs `search_query:` / `search_document:` prefixes ([HF](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5)). |
| **`freelawproject/modernbert-embed-base_finetune_512`** | 768 / 8192 / ModernBERT-base | Card says both cc0-1.0 and apache-2.0, an inconsistency ([HF](https://huggingface.co/freelawproject/modernbert-embed-base_finetune_512)) | **Legal-specific.** Fine-tuned by Free Law Project on CourtListener opinions (2,828 synthetic-query triplets). Uses nomic-style prefixes ([HF](https://huggingface.co/freelawproject/modernbert-embed-base_finetune_512)). It powers CourtListener semantic search, which went live on the site 2026-05-04 ([FLP blog](https://free.law/2026/05/04/semantic-search-on-courtlistener/)). FLP's model card reports it beat base modernbert-embed and multi-qa-mpnet on hit rate and MRR ([FLP wiki](https://wiki.free.law/c/ai-policies-resources/model-cards/semantic-search)). |
| e5 / gte families | — | — | Not researched in detail. Fine alternatives, but no legal-specific evidence found *(judgment)*. |
| legal-bert | — | — | An MLM, not a sentence-embedding model. Unsuitable without retrieval fine-tuning *(judgment)*. |

**API** (paid, must be cached):

| Model | Price / 1M tok | Free tier | Source |
|---|---|---|---|
| `voyage-law-2` (still the current law model, with no v4 law model) | $0.12 | 50M tokens | [Voyage pricing](https://docs.voyageai.com/docs/pricing) |
| `voyage-4-large` / `voyage-4` / `voyage-4-lite` | $0.12 / $0.06 / $0.02 | 200M tokens each | [Voyage pricing](https://docs.voyageai.com/docs/pricing). Batch API is 33% off. |
| OpenAI `text-embedding-3-small` / `-large` | $0.02 / $0.13 | none | [OpenAI pricing](https://developers.openai.com/api/docs/pricing) |
| Cohere Embed | not listed on the page | trial keys: free, rate-limited, non-commercial | [Cohere pricing](https://cohere.com/pricing). Price **UNVERIFIED**. |

Legal benchmark context: on Isaacus's MLEB, Kanon 2 / 2.5 (Isaacus) rank first and voyage-4-large ranks near the top. Voyage Law 2 ranked 8th at launch, ahead of OpenAI 3-large ([HF blog](https://huggingface.co/blog/isaacus/introducing-mleb), [Kanon 2.5 post](https://isaacus.com/blog/introducing-kanon-2-5-embedder)). The benchmark author also builds the top model, so treat these rankings as indicative. Legal RAG Bench found that "retrieval sets the ceiling" for legal RAG ([arXiv](https://arxiv.org/abs/2603.01710)).

*(judgment)* Use **bge-small-en-v1.5** as the fast dense baseline and **FLP modernbert finetune** as the "legal" dense model, both local. If a paid comparison is wanted, voyage-law-2 over about 19M corpus tokens fits inside its **50M free tokens**, so it costs $0 [arithmetic on Voyage's published free tier]. Cache vectors to disk and never call the API in CI.

### 3.3 Vector store

A few thousand to about 40k chunks × 768 float32 ≈ 120 MB. A brute-force cosine is a single `E @ q` matmul in NumPy. No ANN index is needed at this scale *(judgment; arithmetic)*.

| Option | Verdict |
|---|---|
| **NumPy `.npy` + brute force** | **Recommended.** Zero added deps, exact (no ANN recall loss confounding the eval), and the vectors are versionable by sha256. |
| sqlite-vec 0.1.9 (MIT/Apache) | Pre-v1, "expect breaking changes" ([repo](https://github.com/asg017/sqlite-vec)). Only worth it if FTS5 is chosen too. |
| LanceDB 0.42.1 (Apache-2.0), Qdrant, pgvector | Servers or extra runtimes. Unjustified at this scale *(judgment)*. |

Note: LegalBench-RAG itself used sqlite-vec with `text-embedding-3-large` ([paper](https://arxiv.org/html/2408.10343)).

### 3.4 Hybrid fusion: Reciprocal Rank Fusion

`RRFscore(d) = Σ_{r∈R} 1 / (k + r(d))`, with **k = 60** "fixed during a pilot investigation and not altered". In their pilot, MAP was flat from k ≈ 30 to 100 (0.2139–0.2147), so the choice "was not critical". Cormack, Clarke & Büttcher, *Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods*, SIGIR 2009, §1 and Table 1 ([PDF](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf)). It is rank-only, so BM25 and cosine scores need no normalisation. Implement it in about 5 lines; no library is needed *(judgment)*. Fuse the top about 100 from each retriever, then take the top 10.

### 3.5 Rerankers

| Model | Size | Licence | Notes |
|---|---|---|---|
| `cross-encoder/ms-marco-MiniLM-L6-v2` | 22.7M | Apache-2.0 | NDCG@10 TREC-DL19 74.30, MRR@10 MS MARCO dev 39.01, 1,800 docs/s on V100 ([HF](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2)). Cheapest local option. |
| **`BAAI/bge-reranker-v2-m3`** | 0.6B (from bge-m3) | Apache-2.0 | Loaded here with sentence-transformers' `CrossEncoder("BAAI/bge-reranker-v2-m3")`; the card's own example uses `FlagReranker` with max_length 512 ([HF](https://huggingface.co/BAAI/bge-reranker-v2-m3)). |
| `mixedbread-ai/mxbai-rerank-base-v2` | 0.5B (Qwen2) | Apache-2.0 | "Long-context support" (length unspecified) ([HF](https://huggingface.co/mixedbread-ai/mxbai-rerank-base-v2)) |
| Cohere `rerank-v5.0-pro/fast`, `v4.0-*` | API, 32k ctx | paid | Billed per search unit: 1 query + up to 100 docs, with docs over 500 tokens split ([Cohere pricing](https://cohere.com/pricing), [docs](https://docs.cohere.com/docs/rerank)). Price not on the official page. Third parties report v4 at $2.00–2.50 per 1k searches (**UNVERIFIED**). |
| Voyage `rerank-3` / `rerank-3-lite` | API | $0.05 / $0.02 per 1M tok, 200M free | [Voyage pricing](https://docs.voyageai.com/docs/pricing) |

ST 6.3.0 `CrossEncoder.predict(pairs)` / `.rank(query, docs)` ([ST docs via Context7](https://github.com/huggingface/sentence-transformers/blob/v6.3.0/docs/cross_encoder/usage/usage.rst)). Evidence that a reranker can **hurt** on legal text: in LegalBench-RAG, Cohere rerank-english-v3.0 on RCTS chunks raised precision at small k but lowered recall at every k (e.g. R@64 61.06 vs 62.22) ([paper Tables 5–7](https://arxiv.org/html/2408.10343)). This makes "reranker on vs off" a real experiment rather than a foregone conclusion.

*(judgment)* Use **bge-reranker-v2-m3** locally, reranking the top 50 fused chunks. MiniLM-L6 is the fast fallback if MPS latency is bad. ms-marco models are trained on web QA, and how they transfer to opinions is **UNVERIFIED**.

### 3.6 Chunking and char offsets

- LegalBench-RAG compared naive 500-char fixed chunks with LangChain's RecursiveCharacterTextSplitter. RCTS won at low k (P@1 6.41 vs 2.40), while naive won at high k (R@64 76.39 vs 62.22) ([paper Table 5](https://arxiv.org/html/2408.10343)). Chunker choice moves the result in both directions, which supports treating it as an experiment axis.
- **Offsets rule** *(judgment)*: chunk the **exact stored text** of each document and emit `(doc_id, start, end)` for every chunk. Never re-normalise text after offsets are taken. Store `sha256` of each doc text in the manifest (01 §6). Do any whitespace or OCR cleaning *before* both labelling and chunking, then freeze the result. A clean way to get overlap and offsets together: split on a regex of paragraph boundaries (`\n\n`), then pack paragraphs greedily up to N chars with an M-char overlap, keeping `start = para_starts[i]`. This needs about 15 lines and no tokenizer dependency.
- **Size units** *(judgment)*: use characters rather than tokens, so the chunker doesn't depend on any model's tokenizer and the experiment axis is the same for BM25 and every embedder. Candidate grid: 500 / 1,000 / 2,000 chars, overlap 10–15%. bge-small truncates at 512 tokens ([HF](https://huggingface.co/BAAI/bge-small-en-v1.5)), so chunks over about 2,000 chars get silently truncated for that model. Either log truncation or cap the size at 512 tokens.
- **Structure-aware option for opinions:** CAP already splits `casebody` into `head_matter`, `opinions[]` (each with `type`, `author`, `text`), `attorneys`, `judges` and `parties` [measured: `static.case.law/f3d/1/cases/0001-01.json`]. A cheap structure-aware variant: index only `opinions[].text`, keep each opinion (majority, concurrence, dissent) as its own doc segment, and prefix chunks with the case name and cite for BM25. Splitting on Roman-numeral section headings is possible but **UNVERIFIED** as worth the effort.

---

## 4. Generation layer (faithfulness and answer relevance only)

| Option | ID | Price / 1M tok (in / out) | Source |
|---|---|---|---|
| **Claude Haiku 5.5** | `claude-haiku-5-5` | **$0.10 / $0.50** for prompts ≤100k tokens. $0.50 / $2.50 above 100k. Batch: $0.05 / $0.25 | [pricing](https://platform.claude.com/docs/en/about-claude/pricing), [models](https://platform.claude.com/docs/en/about-claude/models/overview) |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | $2 / $10 | same |
| Claude Haiku 4.5 | `claude-haiku-4-5` (alias, **UNVERIFIED**) | $1 / $5 | same |
| Local: MLX-LM 0.32.2 (MIT) | e.g. default `mlx-community/Llama-3.2-3B-Instruct-4bit` | free | Apple Silicon; `mlx_lm.generate` / `mlx_lm.server` ([repo](https://github.com/ml-explore/mlx-lm)) |
| Local: Ollama (MIT) | any GGUF model | free | [repo](https://github.com/ollama/ollama). Model choice and quality for legal faithfulness judging are **UNVERIFIED**. |

The Claude API has no free tier. The minimum credit purchase is $5, and Max/Ultra/Team plans include monthly API credits ([pricing FAQ](https://platform.claude.com/docs/en/about-claude/pricing)). Haiku 5.5 thinking is adaptive and default effort is `medium` ([models](https://platform.claude.com/docs/en/about-claude/models/overview)). Set effort low for judge calls so costs stay predictable *(judgment)*.

*(judgment)* Use **Haiku 5.5** for both generation and the judge, keeping prompts under 100k tokens (10 chunks × 2k chars ≈ 5k tokens, far under the threshold). Cache all outputs. A 3B local model is a weak judge for legal faithfulness, so offer it only as the free path, and label the results as such.

---

## 5. Legal-domain pitfalls for retrieval eval

1. **Citation strings.** "347 U.S. 483", "F.3d", "§ 1983" and "12(b)(6)" get shredded by default tokenizers. FTS5 unicode61, for example, splits on punctuation ([sqlite.org](https://www.sqlite.org/fts5.html)). Use a token regex that keeps `\d+ [A-Z][\w. ]+ \d+` cite patterns, or normalise cites to a single token with eyecite before BM25 ([eyecite](https://github.com/freelawproject/eyecite)). Queries containing a cite are trivial for BM25 and hard for dense models, so tag them as a separate query category *(judgment)*.
2. **Parallel citations and duplicates.** One case has many cites. Cardoza-Fonseca is `480 U.S. 421`, `94 L. Ed. 2d 434`, `107 S. Ct. 1207`, plus vendor cites [measured]. Dedupe the corpus by CAP case `id`. CAP also ships `analysis.simhash` per case for near-duplicate detection [measured]. CourtListener merges CAP with other sources, so mixing the two sources creates duplicates (**UNVERIFIED** degree).
3. **Overruled or negative treatment.** Neither CAP nor the CourtListener bulk files include treatment flags (Shepard's/KeyCite are proprietary; see the naming note in `00-project-brief.md`). Retrieval eval should measure *finding* the passage. "Good law" is out of scope, and the README should say so *(judgment)*. `cites_to[].weight` and CourtListener's citation map give citation depth, not treatment ([wiki](https://wiki.free.law/c/courtlistener/help/api/bulk-data/bulk-legal-data)).
4. **Very long documents.** Sizes range from a median of 25.8k chars to a max of 311k in F.3d 800–809, and 103k for a single U.S. Reports case [measured]. One opinion yields 10–150 chunks, so a doc can flood the top-10 with its own chunks. Report hit@10 on unique docs as well as chunk-level metrics *(judgment)*. Long-context embedders (8192 tok) don't remove the need to chunk for span-level recall *(judgment)*.
5. **OCR noise.** CAP text is OCR of scanned reporters. `analysis.ocr_confidence` has a median of **0.684** (min 0.633) across F.3d 800–809 [measured]. Expect hyphenation splits, page headers and footnote markers inside the text. Gold spans must be located in the *stored* text, never in a cleaned copy (§3.6). `VolumeMetadata.redacted: true` means publisher editorial matter (headnotes) is stripped [measured: `f3d/1/VolumeMetadata.json`]. Don't write queries that rely on West headnotes.
6. **Query leakage.** A query copied from the citing sentence shares vocabulary with the quoted passage, which inflates BM25. A human rewrite is required (01 §6).
7. **Self-citation leakage.** If citing opinions are also in the corpus, the citing sentence itself often ranks first for its own query. Exclude query-source opinions from the corpus, or exclude their chunks at scoring time *(judgment)*.

---

## Recommended minimal stack (with versions)

| Layer | Choice | Version (PyPI, 2026-12-19) | Licence | Cost |
|---|---|---|---|---|
| Python | 3.12 or 3.13 via `uv`. Local Homebrew is 3.15.3 [measured], and wheel availability for torch/numpy on 3.15 is **UNVERIFIED** | — | — | free |
| Corpus | CAP static JSON+HTML, F.3d/U.S./F.2d cited cases, about 2–3k opinions | snapshot by date + sha256 | "without restriction" | free |
| Citation parsing (mining only) | eyecite | 2.7.8 | BSD-2 | free |
| BM25 | bm25s + PyStemmer | 0.3.17 / 3.2.1 | MIT / MIT+BSD | free |
| Dense | sentence-transformers (MPS auto) with bge-small-en-v1.5 and FLP modernbert-embed finetune | 6.3.0 (torch 2.16.0) | Apache / MIT / Apache-or-CC0 | free |
| Vectors | NumPy `.npy`, brute-force cosine | numpy 2.5.5 | BSD | free |
| Fusion | RRF k=60, hand-rolled | — | — | free |
| Reranker | bge-reranker-v2-m3 (fallback ms-marco-MiniLM-L6-v2) via `CrossEncoder` | — | Apache-2.0 | free |
| Generation and judge | Claude Haiku 5.5 `claude-haiku-5-5` via `anthropic` SDK | 2.23.0 | — | ~cents/run |
| Optional external check | LegalBench-RAG-mini loader | data from Dropbox | MIT code; upstream CC BY 4.0 / MIT | free |

## Estimated total cost

- **Build and retrieval runs:** **$0**. Everything is local. CAP downloads are tens to hundreds of MB (vol zip ≈ 6.8 MB [measured]).
- **Generation eval, per run** (100 queries, Haiku 5.5): about 5k input + 400 output tokens for the answer, and about 6k + 300 for the judge, per query. That is about 1.1M in × $0.10 + 70k out × $0.50 ≈ **$0.15/run**, or about **$0.08 with Batch** [arithmetic on [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing); token counts are estimates].
- **Optional LLM drafting of candidate queries** for human review (about 300 candidates × 3k tokens): **< $0.15** once [same arithmetic].
- **Optional paid comparisons:** voyage-law-2 corpus embedding is about 19M tokens, inside the 50M free tier, so $0; beyond that, $0.12/M ([Voyage](https://docs.voyageai.com/docs/pricing)). Cohere rerank is about 100 searches per config per run, roughly $0.20–0.25/run at third-party-reported rates (**UNVERIFIED**).
- **Minimum cash outlay if Claude is used:** the $5 credit minimum, unless the plan includes API credits ([pricing FAQ](https://platform.claude.com/docs/en/about-claude/pricing)). **Free path:** a local MLX or Ollama judge, or skip generation metrics in v1.

## Open decisions for the human

1. **Corpus:** CAP precedent slice (recommended; fits "missed precedent") vs LegalBench-RAG-mini (ready labels, but contracts) vs both (CAP gated, LegalBench as external sanity check).
2. **Slice shape:** which circuit or practice area to theme the "firm" on, e.g. one circuit, or immigration/§ 1983/ERISA picked via `cites_to` clusters? Corpus cap of about 1k vs about 3k opinions, depending on measured embed time.
3. **Mining rule:** gold span = quoted text found in the cited opinion (precise but fewer items) vs the whole pin-cited page window (more items, coarser spans).
4. **Dense models compared:** general (bge-small) vs legal (FLP modernbert) vs paid (voyage-law-2, free within its tier). Is one paid model in the comparison table worth the API key?
5. **Reranker:** bge-reranker-v2-m3 (better, slower on MPS, latency **UNVERIFIED**) vs MiniLM-L6 (fast, web-trained).
6. **Chunk unit:** chars (recommended) vs tokens. Plain fixed windows vs paragraph-packed vs opinion-section-aware.
7. **Generation judge:** Haiku 5.5 API (about $0.15/run) vs local MLX/Ollama (free, weaker) vs drop it from v1.
8. **Python pin:** 3.12 vs 3.13 (check torch and sentence-transformers wheels before deciding).
