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

1. Start a session in this folder and load the `ponytail` skill.
2. `/implement` one ticket (it drives `/tdd` and `/code-review`), then `/clear` before the next.
3. Work the frontier: a ticket is ready when every issue blocking it is closed.
4. `/retro` after ticket 12.

## Things the next session should know

- The user is not a lawyer and not deeply technical. Explain in plain terms, make technical choices yourself, and bring them only decisions that are theirs: review work, money, and going public.
- The user decided the golden set is model-reviewed, not human-reviewed (ADR-0002, amended). Tickets 03, 08, 10 and 11 say they need the human reviewer; they don't. A model reviewer does that work in a separate pass, and its model id is recorded. Never write "human-reviewed" anywhere. Offer the user an optional spot check of 20 random items in ticket 03.
- Ticket 11 spends money (about $6 estimated). Show the measured cost and get a yes first.
- The triage labels were deliberately not created, so tickets carry no `ready-for-agent` label.
- The repo stays private until the README and results are in place; the user decides when to flip it.
- The Find Case Law site asks AI agents not to fetch from it. Not needed for this project; don't.
- Unmeasured risk: how long the gate takes on a GitHub hosted runner. Ticket 04 records it; ticket 09 decides the fallback if it is too slow.
