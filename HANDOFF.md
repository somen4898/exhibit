# Handoff: Exhibit (start here)

Design is finished and approved (2026-12-19). No product code exists yet. The work is now one ticket at a time.

## Where things are

- **Spec:** GitHub issue #1 on `somen4898/exhibit` (private). Approved by the user.
- **Tickets:** issues #2 to #13, titled `01:` to `12:`, sub-issues of #1 with native blocked-by links. Start with #2 (`01: Evaluate a keyword config on a fixture corpus`); it has no blockers.
- **Vocabulary:** `GLOSSARY.md`. Use its terms in code, tests and issues.
- **Decisions:** `docs/adr/` (0001 corpus choice, 0002 how the golden set is built).
- **Research:** `docs/research/` 00 to 04. File 04 is the methodology the spec follows.
- **Prototype:** `.scratch/prototype-mining-yield/` (uncommitted, throwaway). `RESULTS.md` has the mining funnel and the embedding timings; ticket 02 reuses its quote locator.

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
