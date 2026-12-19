# Handoff: legal retrieval eval harness (start here)

You are picking this up in the terminal (`claude` CLI). The previous session (Claude desktop app, 2026-12-19) researched the project. Nothing is built yet, there's no git repo, and no decisions have been made. **The user makes the decisions; your job is to grill, then spec.**

## Read in this order

1. `docs/research/00-project-brief.md`: the original spec, ship gate, user constraints, the skills workflow, and name candidates.
2. `docs/research/01-evaluation-methodology-and-tooling.md`: metrics, chunk-fair relevance, statistics for the CI gate, Ragas/DeepEval vs a hand-rolled judge. Cited.
3. `docs/research/02-corpus-and-retrieval-pipeline.md`: corpus choice (Caselaw Access Project), mining method, local retrieval stack, costs. Cited.

Items marked UNVERIFIED in those files have not been checked; confirm one before a decision depends on it. A spot check on 2026-12-19 confirmed static.case.law is live, bm25s is 0.3.17 and sentence-transformers is 6.3.0.

## Standing rules for this project

- **Ponytail (full):** the smallest complete change. Standard library first, no speculative abstractions, one small check for every non-trivial piece of logic. Call the Skill tool for `ponytail` at session start.
- **Matt Pocock skills main flow.** Keep the grilling, spec and tickets in one unbroken context window: don't compact before `/to-tickets`.
- Free/local by default. State any per-use cost (e.g. a Claude API judge) and offer the free alternative.
- It's a portfolio piece: the README, results table and red-CI evidence are deliverables, not extras.

## Next steps

1. `git init`, then `/setup-matt-pocock-skills`. Recommended answers: local-markdown tracker under `.scratch/` until a GitHub remote exists, single-context docs. It will ask whether to create `CLAUDE.md` or `AGENTS.md`; recommend `CLAUDE.md`.
2. `/grill-with-docs`, which writes `GLOSSARY.md` and ADRs as you go. Use the design tree below as the starting frontier.
3. `/prototype` only if the span-match rule or the mining yield can't be settled on paper (likely candidate: "how many usable gold spans does pin-cite + quote mining give per 100 citing opinions?").
4. `/to-spec`. Its template covers the PRD (problem, user stories) and the technical design (implementation and testing decisions), so there's no separate TRD.
5. `/to-tickets`, then `/implement` per ticket (it drives `/tdd` and `/code-review`), with `/clear` between tickets.
6. `/retro`.

## Draft shape (a strawman for grilling, not decided)

Every value is the research recommendation; the user may overturn any of them.

- **Corpus:** Caselaw Access Project static JSON/HTML. About 100 recent F.3d citing opinions give the queries; the about 2–3k opinions they cite form the corpus. Snapshot pinned by date and sha256.
- **Golden set:** about 100 items, `(query, category, doc_id, start, end)` in character offsets, mined from pin cite + quoted phrase, then human-reviewed. JSONL in git with a version field and a dev/test split.
- **Retrieval configs:** BM25 (bm25s), dense (sentence-transformers: bge-small vs FLP modernbert legal), hybrid via RRF k=60, reranker (bge-reranker-v2-m3) on/off, chunk size as a character window with overlap. Brute-force NumPy cosine, no vector DB.
- **Metrics (hand-rolled, stdlib):** recall@10, hit@10, MRR@10, nDCG@10, span-recall@10 and retrieved chars@10, overall and per category. Relevance is chunk/gold-span overlap. Merge retrieved spans before measuring span recall, because LegalBench-RAG's scorer double-counts overlapping chunks. A dev-only test cross-checks against ranx or ir-measures.
- **CI gate:** pytest compares against a committed `baseline.json` and fails if recall@10 drops more than 1.0 point. It's a deterministic tripwire: pinned models, cached embeddings, exact search, stable tie-breaks. It also prints the flipped queries and a paired randomization p-value (informational). No network or paid APIs in CI.
- **Generation eval:** a separate local script with a hand-written Claude judge (faithfulness with evidence IDs, 1–5 answer relevance). Haiku 5.5 costs about $0.15 per 100-query run; the free fallback is a local MLX/Ollama judge, or dropping it from v1. Results go in a separate table.
- **Deliverables:** a comparison table across ≥3 configs, a recommendation with the tradeoff (recall vs retrieved context vs latency), a PR deliberately going red, and the five failing queries with their causes.

## Design tree: the first grilling frontier

Ask these in round 1. They have no prerequisites. Recommended answers are in the research files.

1. **Name:** Exhibit / Stare / Voir Dire / Recall Gate / other? (Renaming the folder is cheap.)
2. **Corpus:** CAP precedent slice (recommended) vs LegalBench-RAG-mini vs both (CAP gated, LegalBench as an outside sanity check).
3. **Golden-set reviewer:** the user alone (single annotator, stated openly in the README) or a legal reviewer?
4. **Generation layer in v1:** Claude API judge (about $0.15/run, needs ≥$5 credit) vs local judge vs defer to v2.
5. **Language/tooling:** Python 3.12 or 3.13 via `uv` (Homebrew has 3.15, and torch wheel support there is UNVERIFIED).

The round after (these depend on round 1): slice theme (circuit or practice area), mining rule (exact quote vs pin-cited page window), relevance rule (any overlap vs ≥50%; binary vs graded), chunk-size comparison at fixed k vs fixed character budget (recommended: report both), which dense models go in the table, reranker choice, dev/test split size, and whether the gate adds per-category floors.

Later (fog): README/results presentation, demo GIF, GitHub Actions caching for model weights, whether one paid embedding model (voyage-law-2, free tier) appears in the table.

## Explicitly out of scope (so far)

Overruled-precedent detection (CAP has no data for it), a UI, production serving, and fine-tuning.

## Suggested skills

`ponytail`, `setup-matt-pocock-skills`, `grill-with-docs` (it calls `grilling` and `domain-modeling`), `prototype` (if needed), `to-spec`, `to-tickets`, `implement`, `tdd`, `code-review`, `pr`, `retro`, `context7-mcp` before writing library code.

## Kickoff prompt to paste into the terminal

```
Read HANDOFF.md and the three files in docs/research/. Load the ponytail skill. Then git init and run /setup-matt-pocock-skills, then /grill-with-docs starting from the design tree in HANDOFF.md.
```
