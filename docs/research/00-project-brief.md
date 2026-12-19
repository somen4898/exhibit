# Project brief: legal retrieval eval harness

Working name until renamed: `legal-retrieval-eval`. Original name in the source was "Groundtruth"; the user wants a new one (see Naming below).

Source: project 04 of Bashiri Smith's (baswe.ai) "Six projects that prove you can do the job" build guide, shown in an Instagram reel (2026-12-07) and a LinkedIn post (2026-11-20). Purpose for us: a portfolio project.

## The original spec (paraphrased from the card)

- **Skill:** retrieval evaluation. **Level:** foundational. **Effort:** one weekend.
- **Use case:** a 60-attorney firm has a research assistant over 20 years of case files and filings. Every week someone changes chunk size, swaps the embedding model or adds a reranker, and nobody can say whether last month's version was better. A missed precedent is a malpractice conversation, so opinion is not evidence.
- **What it proves:** you can prove a retrieval change was an improvement instead of asserting it.
- **The build:**
  1. Golden set of 100 query→passage pairs mined from real filings, reviewed by a human, not invented by a model in one shot.
  2. Retrieval metrics: recall@k, MRR, nDCG, reported per query category so failures are legible.
  3. A generation layer on top: faithfulness and answer relevance, kept separate from the retrieval numbers.
  4. A regression harness in CI that fails the pull request when recall@10 drops by more than a point.
- **Stack suggested:** Ragas or custom scorers, pytest, a versioned dataset file, a simple comparison report.
- **Ship gate (definition of done):**
  1. Three configurations compared: chunk size, hybrid vs dense, reranker on vs off.
  2. A results table plus a written recommendation with the tradeoff stated.
  3. The CI gate wired and demonstrated failing on a deliberately bad change.
  4. A short error analysis naming the five queries that still fail, and why.
- **What it signals:** you separate retrieval failure from generation failure. Most teams can't, which is why their systems plateau at demo quality.
- **The trap:** eyeballing five queries, feeling good, shipping. That's a demo, and an interviewer can tell in one question.

The guide's own advice: start here, because this project makes every other project in the series measurable.

## Constraints from the user

- **Ponytail:** minimal, optimized code. Fewest dependencies, no speculative abstractions, every non-trivial branch has a check.
- **Matt Pocock skills workflow** (see below), run in the terminal (`claude` CLI), not the desktop app.
- Prefer free/local tools or the user's Claude subscription. Any per-use cost (paid APIs) must be stated up front with a free alternative.
- It's a portfolio piece: output quality and a clear README/results matter as much as the code.
- Architecture is open: research informs it, the user decides during grilling.

## Workflow (Matt Pocock skills, main flow)

1. `/setup-matt-pocock-skills`: configure the issue tracker (likely local markdown under `.scratch/` until a GitHub remote exists), single-context domain docs.
2. `/research` ✅ done in the desktop app; output is in this folder (`01-…`, `02-…`).
3. `/grill-with-docs`: interview the user on the design tree; writes `GLOSSARY.md` and ADRs as decisions land.
4. `/prototype` only if a question needs runnable code to settle (e.g. span-matching rule).
5. `/to-spec`: the PRD + technical decisions (the spec template covers both: user stories + implementation + testing decisions).
6. `/to-tickets`: tracer-bullet tickets with blocking edges.
7. `/implement` per ticket (drives `/tdd`, ends with `/code-review`), `/clear` between tickets.
8. `/retro` after the build.

Keep steps 3–6 in one context window (don't compact before `/to-tickets`).

## Naming

Candidates (user to pick in grilling):

- **Exhibit**: evidence that a retrieval change helped; fits the legal framing.
- **Stare** (from *stare decisis*, "stand by what was decided"): the CI gate stops regressions against the committed baseline.
- **Voir Dire**: the examination before trial; here, of each retrieval config.
- **Recall Gate**: plain and descriptive.

Avoid: Shepard / KeyCite (trademarks of LexisNexis / Thomson Reuters).
