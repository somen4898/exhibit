# Exhibit

A retrieval evaluation harness for a legal research assistant: a golden set, retrieval metrics, and a CI gate that fails a pull request when recall@10 regresses. Background and research are in `docs/research/`.

## Standing rules

- **Ponytail (full):** the smallest complete change. Standard library first, no speculative abstractions, one small check for every non-trivial piece of logic. Call the Skill tool for `ponytail` at session start.
- **Free and local by default.** State any per-use cost (e.g. a Claude API judge) and offer the free alternative before using it. No network or paid APIs in CI.
- **It's a portfolio piece.** The README, the results table and the red-CI evidence are deliverables.
- Look up library docs with Context7 before writing code against a library.

## Workflow

This project is built with the Matt Pocock engineering skills (plugin `mattpocock-skills`).

- Build one ticket at a time with `implement`, which drives `tdd` (tests first, through public interfaces) and `code-review`. An agent that cannot invoke `implement` reads its `SKILL.md` in the plugin and follows it.
- Changes to the design go through `grill-with-docs`, then `to-spec` and `to-tickets`. Terms and decisions settled along the way go into `GLOSSARY.md` and `docs/adr/` with `domain-modeling`.
- Use `diagnosing-bugs` for anything broken, and `retro` after the last ticket.

## Agent skills

### Issue tracker

Issues and specs live as GitHub issues, managed with the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
