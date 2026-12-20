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
- Ticket 11 spends money (about $6 estimated). Show the measured cost and get a yes first.
- The triage labels were deliberately not created, so tickets carry no `ready-for-agent` label.
- The repo stays private until the README and results are in place; the user decides when to flip it.
- The Find Case Law site asks AI agents not to fetch from it. Not needed for this project; don't.
- Unmeasured risk: how long the gate takes on a GitHub hosted runner. Ticket 04 records it; ticket 09 decides the fallback if it is too slow.
