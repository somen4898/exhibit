# Exhibit

Exhibit measures how well a legal research assistant's search finds the passage that answers a lawyer's question, so that a change to the search can be shown to help or hurt.

## Language

### Documents

**Opinion**:
A court's written decision in one case. The unit the corpus is made of.
_Avoid_: case, judgment, document, filing

**Citing opinion**:
An opinion that quotes an earlier opinion and gives a pin cite. Golden items are mined from citing opinions, which are never part of the corpus.
_Avoid_: query opinion, source case

**Cited opinion**:
An opinion that a citing opinion quotes.
_Avoid_: precedent, target case

**Corpus**:
The fixed set of opinions the search runs over: the cited opinions plus distractor opinions that no golden item points to.
_Avoid_: index, knowledge base, dataset

**Pin cite**:
The page number in a citation that says where in the cited opinion the quoted text appears.
_Avoid_: pinpoint, page cite

### Mining

**Candidate**:
A quote of at least 80 characters in a citing opinion, followed by a citation with a pin cite. A candidate becomes a golden item only after review.
_Avoid_: sample, hit, match

**Located**:
A candidate whose quote was found exactly once in the cited opinion's stored text.

**Clean**:
A located candidate that is on the pin-cited page, is not a quotation of a third opinion, and is quoted by only one citing opinion in the mined range.

**Funnel**:
The counts of citing opinions and of candidates at each mining stage: candidates, located, on page, clean.

### The golden set

**Golden set**:
The reviewed collection of golden items that every config is scored against. Review is by a model, per ADR-0002.
_Avoid_: answer key, test set, eval set, benchmark

**Golden item**:
One query, its category, and the gold spans that answer it.
_Avoid_: example, case, pair, row

**Query**:
A plain-English question a lawyer might ask, written so that it does not reuse the wording of its gold span.
_Avoid_: question, prompt, search

**Gold span**:
A passage that answers a query, identified by the opinion it is in and its start and end character positions in that opinion's stored text.
_Avoid_: gold passage, label, answer, gold chunk

**Category**:
The type of query, assigned after reading the mined data. Results are reported per category.
_Avoid_: segment, tag, topic

**Tuning split**:
The 60% of golden items that configs are compared, chosen and debugged on.
_Avoid_: dev set, train set, validation set

**Held-out split**:
The 40% of golden items used only for the final results table.
_Avoid_: test set

**Hole**:
A passage that answers a query but is not yet recorded as a gold span, so a config that retrieves it is wrongly scored as a miss.
_Avoid_: missing label, false negative

### Search and scoring

**Chunk**:
A contiguous piece of one opinion that the search can return, carrying its own start and end character positions.
_Avoid_: passage, segment, split

**Config**:
One complete search setup: chunk size, retrieval method (keyword, dense or hybrid), the embedding model when retrieval is dense or hybrid, and the reranker if results are reranked.
_Avoid_: pipeline, variant, system, model

**Hybrid**:
A retrieval method that merges the results of keyword search and dense search by reciprocal rank fusion.

**Reranker**:
A model that reads a query together with each of the top results of a retrieval method and re-sorts them.

**Ladder**:
The ordered list of configs the comparison report runs, each one a **step** compared with an earlier step on the same queries.

**Gained and lost**:
The queries that are a hit in a step and a miss in the step it is compared with, and the reverse.

**Recall within the budget**:
The share of queries with a relevant chunk among the ranked chunks read in order until the next would pass 10,000 characters. It does not reward a config for returning larger chunks.

**Within noise**:
The fixed wording for a difference whose paired bootstrap 95% interval includes zero; no direction is claimed for it.

**Hole filling**:
Reading what the configs retrieved for a tuning-split query and recording every passage that also answers it as an extra gold span, so a config is not scored as missing when it finds a different right answer.

**Confirmation pass**:
A second review of every passage the hole-filling reviewer accepted, on the quoted text alone; only confirmed holes are kept.

**Control**:
An item with a known right verdict mixed unmarked into a review sheet to check the reviewer: a positive control should be accepted, a negative control rejected, and a hard negative control is on the query's subject without answering it.

**Self-agreement**:
The share of 20 items on which the reviewer, asked again without seeing its first verdict, gives the same verdict.

**Relevant**:
A chunk is relevant to a query when it contains at least half of the characters of any of that query's gold spans. Relevance is yes or no.
_Avoid_: correct, matching

**Hit**:
A query for which at least one of the top results overlaps a gold span.
_Avoid_: match, success

**Baseline**:
The committed scores of the chosen config, which the gate compares every pull request against.
_Avoid_: reference, snapshot

**Gate**:
The automatic check that fails a pull request when recall@10 over the whole golden set drops by more than one point from the baseline. It is a tripwire for regressions, not evidence that one config is better than another.
_Avoid_: guard, regression test, threshold

**Decoy**:
A query deliberately paired with another item's gold span and hidden in a review sheet, to check that the reviewer rejects a mismatch.

**Oracle run**:
A scoring run fed the gold spans themselves, which must score near 100% and proves the scoring works.

**Null run**:
A scoring run fed random or empty results, which must score near 0%.

### Answers

**Generator**:
The model that writes an answer from the retrieved chunks.

**Judge**:
A different model from the generator that marks each answer pass or fail on one criterion at a time.
_Avoid_: grader, evaluator, scorer

**Drafter**:
The model that writes the first version of each query from a candidate. A different model from the reviewer.

**Reviewer**:
The model that accepts, rewords or rejects candidates, fills holes and labels failure causes. Not the judge, and not a person.
_Avoid_: annotator, labeller
