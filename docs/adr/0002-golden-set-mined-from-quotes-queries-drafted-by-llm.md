# Gold spans are mined from verbatim quotes, and queries are LLM-drafted then human-approved

A gold span exists only where a citing opinion quotes the cited opinion word for word, so every span can be located by string match and checked by eye; citations with a pin cite but no quote are discarded, which costs yield. Each query is drafted by an LLM from the citing sentence and then approved, reworded or rejected by the single reviewer, who is not a lawyer and could not realistically write about 100 legal questions unaided.

## Consequences

- LLM-drafted queries can paraphrase their passage, which favours keyword search. The README reports the word overlap between each query and its gold span, and recall for the low-overlap and high-overlap halves.
- With one reviewer there is no inter-annotator agreement. The reviewer re-labels 20 items blind after a week and the self-agreement rate is reported.
- Holes are filled only for misses in the tuning split, so held-out scores are a lower bound.
