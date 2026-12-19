# The corpus is US case law from the Caselaw Access Project, not UK judgments

The golden set is mined from citations that carry a pin cite and a quoted phrase, so the corpus has to be one where such citations are plentiful and resolvable. We chose US federal opinions from the Caselaw Access Project: the data is released without restriction, and in a measured sample 89% of resolvable case citations carried a pin-cite page. A UK corpus was preferred in principle but rejected on 2026-12-19 because its mining yield was unproven and looked poor.

## Considered Options

- **UK Supreme Court and Privy Council judgments (Open Government Licence).** Usable licence, but a three-judgment sample gave only 0, 2 and 5 paragraph pinpoints, most pointing to courts outside the corpus.
- **The National Archives' Find Case Law.** Best UK data, but the Open Justice Licence excludes computational analysis, including building a search index, without a separately granted licence.
- **LegalBench-RAG-mini.** Ready-made span labels, but contracts and privacy policies, not precedent. Left out of v1.

Details are in `docs/research/02-corpus-and-retrieval-pipeline.md` and `docs/research/03-uk-corpora.md`.
