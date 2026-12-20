# Gold spans are mined from verbatim quotes, and queries are drafted and reviewed by a model

A gold span exists only where a citing opinion quotes the cited opinion word for word, so every span can be located by string match and checked by eye; citations with a pin cite but no quote are discarded, which costs yield. Each query is drafted by an LLM from the citing sentence, and each golden item is then accepted, reworded or rejected by a model reviewer in a separate pass, not by a person. The repo owner is not a lawyer and decided on 2026-12-19 that reviewing 100 to 200 candidates by hand was not worth the time for a portfolio project; the original brief asked for human review, so this is a deliberate deviation.

## Consequences

- The README must say "model-reviewed" and must never say "human-reviewed". The reviewing model's id is recorded on every golden item.
- The reviewer runs as a separate pass from drafting and sees the gold span in its surrounding context, so it is not approving its own draft in the same breath. It is still the same family of model, and that is stated as a limitation.
- A human spot check of a random 20 items is recommended and optional. If it is done, the agreement rate is reported; if not, the README says no human audited the golden set.
- LLM-drafted queries can paraphrase their passage, which favours keyword search. The README reports the word overlap between each query and its gold span, and recall for the low-overlap and high-overlap halves.
- Hole filling, failure-cause labels and the answer labels used to validate the judge are also produced by a model reviewer. For judge validation the reviewer must be a different, stronger model than the judge, and the result is reported as agreement with that model, not with a person.
- Holes are filled only for misses in the tuning split, so held-out scores are a lower bound.
- Amended 2026-12-20: after the first review looked lenient, every item that passed it was reviewed twice more by a model given only the query and the gold span in context, with hidden decoys to check the reviewer. A golden item is kept when the passage at its gold span answers the query. The gold span stays the verbatim quote and may be a fragment of that passage: it marks where the answer is, and a retrieved chunk always carries the rest of the sentence. Rejecting every fragment was tried and dropped, because it cut the golden set to 64 for a property of mined quotes, not for wrong labels.
