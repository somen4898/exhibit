# Handoff: Exhibit (start here)

Design is finished and approved (2026-12-19). The build is under way, one ticket at a time; see "What is built" below for the current state.

## Where things are

- **Spec:** GitHub issue #1 on `somen4898/exhibit` (private). Approved by the user.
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

## How to work

The build is run from Paradev. The repo is the Paradev project `exhibit` (project id `4b5a664b-6579-464c-9216-41ae16263c7b`).

- An **orchestrator** session (workspace "Exhibit orchestrator", on the project's own checkout) owns the ticket list. It writes no product code. It uses the `paradev:orchestrate` skill to start one worker per ticket, each in its own worktree workspace and branch, checks each worker's evidence, and merges.
- A **worker** implements one ticket with the `ponytail` and mattpocock `implement` skills (which drive `tdd` and `code-review`), opens a pull request that closes its issue, and does not merge.
- Work the frontier: a ticket is ready when every issue blocking it is closed. Tickets that touch different parts of the code may run in parallel in separate workspaces.
- **Merging:** the orchestrator may squash-merge a worker's pull request into `main` once it has itself run the tests on that branch and checked every acceptance criterion against real output. No force-pushes, no direct commits of product code to `main`.
- `/retro` after ticket 12.

## Things the next session should know

- The user is not a lawyer and not deeply technical. Explain in plain terms, make technical choices yourself, and bring them only decisions that are theirs: review work, money, and going public.
- The user decided the golden set is model-reviewed, not human-reviewed (ADR-0002, amended). Tickets 03, 08, 10 and 11 say they need the human reviewer; they don't. A model reviewer does that work in a separate pass, and its model id is recorded. Never write "human-reviewed" anywhere. Offer the user an optional spot check of 20 random items in ticket 03.
- Ticket 11 spends money (about $6 estimated). Show the measured cost and get a yes first.
- The triage labels were deliberately not created, so tickets carry no `ready-for-agent` label.
- The repo stays private until the README and results are in place; the user decides when to flip it.
- The Find Case Law site asks AI agents not to fetch from it. Not needed for this project; don't.
- Unmeasured risk: how long the gate takes on a GitHub hosted runner. Ticket 04 records it; ticket 09 decides the fallback if it is too slow.
