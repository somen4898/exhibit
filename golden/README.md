# The golden set, its three reviews and hole filling

All three reviews, hole filling, its confirmation pass and the blind re-label are by a model. No person has reviewed the items. The repo owner's spot check of 20 items is recorded in the top-level README and is not a review.

| File | What it is |
| --- | --- |
| `candidates.jsonl` | The 200 mined candidates. |
| `review.jsonl` | First review: the drafted query and the decision on every candidate. |
| `review2.jsonl` | Second review: one row per passed item and per decoy. |
| `review3.jsonl` | Third review: one row per item the second review rejected as a fragment, and per decoy. |
| `categories.json` | Category definitions and each golden item's category. |
| `hole_review.jsonl` | Hole filling: one row per passage the reviewer read, and per control. |
| `hole_confirmation.jsonl` | The confirmation pass: one row per yes of the hole review, and per control. |
| `relabel.jsonl` | The blind re-label: 20 items judged again, each new verdict beside the first. |
| `golden_set.jsonl` | The golden set, version 3: 112 golden items, 78 gold spans added by hole filling on 32 tuning items. |
| `word_overlap.txt` | Output of `exhibit overlap`: each query against its mined gold span. Unchanged by hole filling. |
| `corpus_manifest.json` | The 1,000 opinions of the corpus. Unchanged by the later reviews. |

## The rule

A golden item is kept when the passage at its gold span answers the query. The gold span may be a fragment of that passage.

A gold span is the words a citing opinion quoted (ADR-0002), so it often starts or stops mid-sentence. It marks a location: a chunk is relevant when it holds at least half of the span, and such a chunk carries the rest of the sentence. A fragment is therefore not a wrong label. An item is wrong when the passage at that location does not answer its query. Gold spans are unchanged by the reviews.

## Why there are three reviews

The first reviewer saw the citing sentence and the drafted query next to the gold span, so it could tell what the drafter meant. It rejected 49 of 200 candidates, 48 of them as boilerplate or a fragment. The second review asked whether each passed item holds up without that help, and was told to reject any gold span that does not make sense read alone. That rule rejected 76 items for being fragments, which is a property of mined quotes and not an error. The third review judged those 76 again on the complete sentence around the gold span.

## What the reviewer was shown, in both later reviews

**Reviewer:** `claude-opus-5-5`, one run with a fresh context per sheet (seven sheets in the second review, four in the third). Each run reported that model id itself. The drafter was `claude-fable-5-2`.

A sheet of 21 to 27 numbered items. For each item: the query, and the gold span between `[[` and `]]` inside the 200 characters of the opinion before and after it. Nothing else: not the citing sentence, the quote as the citing opinion wrote it, the names or citations of the cases, the category, the drafted query, any earlier decision, or the item's id. It was not told the items had been reviewed before, or that decoys existed. A decoy is the query of one golden item with the gold span of an item in a different category, placed on a sheet that holds neither of those items; the reviewer should reject it as not answered.

The instructions are `SECOND_INSTRUCTIONS` and `THIRD_INSTRUCTIONS` in `src/exhibit/golden.py`, printed at the top of every sheet. `uv run exhibit second-review-sheet --corpus DATA/opinions --sheet N` prints sheet N of the second review exactly as it was given, and with `--third` sheet N of the third.

## The second review (2026-12-20)

All 151 items that passed the first review (the 120 of golden set v1 and the 31 not used), in a seeded random order, plus 10 decoys. The reviewer answered four questions, wrote a one-sentence justification, then gave a verdict: does the gold span itself answer the query, is the query specific, does the span make sense read alone, and does the query repeat the span's wording.

| | kept | rejected: fragment | rejected: not-answered | rejected: leak | rejected: generic |
| --- | --- | --- | --- | --- | --- |
| 120 items of golden set v1 | 58 | 57 | 4 | 1 | 0 |
| 31 unused items | 12 | 19 | 0 | 0 | 0 |
| 10 decoys | 0 | 0 | 10 | 0 | 0 |

## The third review (2026-12-20)

The 76 items the second review rejected as a fragment, in a seeded random order, plus 8 new decoys, two on each sheet. The question: "read the complete sentence or sentences that contain the marked text. Do they, as written in the opinion, answer the query?" Then the wording check, a one-sentence justification and a verdict: keep only on yes.

| | kept | rejected: not-answered | rejected: leak |
| --- | --- | --- | --- |
| 57 items of golden set v1 | 54 | 3 | 0 |
| 19 unused items | 18 | 1 | 0 |
| 8 decoys | 0 | 8 | 0 |

Every decoy was rejected as not answered in both reviews (10 of 10, then 8 of 8), so each ran once.

Of the four items the first review's worker named as borderline, two are out (q-4340862, not answered in the second review; q-6055613, not answered in the third). The other two were rejected as fragments and then kept on their sentence: q-4347345 is in golden set v2, and q-4340924 was never used, so it is in neither version.

## Limits

- The third review kept 72 of 76, and one sheet kept all 19 of its real items. The decoys show the reviewer notices a passage about something else. They do not show that it catches a passage on the right subject that only half answers the query, which is the error that matters here.
- The second review's sheets were not equally strict: the share kept runs from 6 of 22 on sheet 4 to 15 of 22 on sheet 1, each read by a separate run of the same model. An item's second verdict depended partly on the sheet it landed on. The third review's sheets kept 17 to 19 of 19.
- The 58 items the second review kept were judged on the span alone, a harder test than the one the 54 others passed.
- The second reviewer never chose `generic`.
- In the second review the decoys were uneven: five on one sheet, none on three.
- Drafter and reviewers are models of the same family and may share blind spots.

## `review2.jsonl` and `review3.jsonl`

One JSON object per line, in sheet order:

- `n`: the item's number on the sheets, all the reviewer saw of its identity. `sheet`: 1 to 7, or 1 to 4.
- `id`: the golden item id, or `decoy-01` and up. `decoy`: true or false. A decoy also has `query_of` and `span_of`, the items its query and its gold span come from.
- The reviewer's answers, in the order it gave them. Second review: `answered` (`yes`, `partly`, `no`), `specific` (`specific`, `generic`), `standalone` (`standalone`, `fragment`), `leak` (`no`, `yes`). Third review: `answered` and `leak`.
- `justification`: its one sentence, written before the verdict.
- `verdict`: `keep` or `reject`, and for a rejection one `reason`: `not-answered`, `generic`, `fragment` or `leak`. `record-second-review` refuses a verdict that does not follow from the row's own answers.
- `reviewer`: the model id.

## Golden set v2

The 120 items of v1, minus the 5 the second review rejected as not answered or for a leak, minus the 3 fragments the third review rejected: 112 golden items, 66 tuning and 46 held-out. Each has the id, query, category and split it had in v1.

Removed: q-4340862, q-4341952, q-4346837, q-4347070 (not answered, second review), q-4346328 (leak, second review), q-4340165, q-4342018, q-6055613 (not answered, third review).

No item was added: 112 is above the minimum of 100, so the 30 unused items that passed stay unused.

Every item has `"version": 2` and says how it passed: `second_review` is `kept` (58 items) or `fragment` (54 items), with `second_reviewer`; a `fragment` item also has `third_review` `kept` and `third_reviewer`.

| Category | tuning | held-out |
| --- | --- | --- |
| civil-procedure | 10 | 5 |
| commercial | 14 | 10 |
| constitutional | 7 | 5 |
| criminal | 13 | 10 |
| labor-employment | 6 | 5 |
| regulatory | 8 | 5 |
| sentencing-postconviction | 8 | 6 |

The cited opinions of removed items stay in the corpus as distractors.

## Hole filling (2026-12-20)

A hole is a passage that answers a query but is not recorded as a gold span, so a config that retrieves it is scored as a miss. Holes were looked for on the tuning split only.

**The listing.** `exhibit hole-listing` runs the eight configs of the ladder (`LADDER` in `src/exhibit/report.py`) on the 66 tuning queries. For every query that at least one config missed, it pools the top 10 results of all eight and merges overlapping chunks of one opinion into one passage, so each stretch of text is read once. Passages that hold at least half of the query's gold span are left out. 55 of the 66 queries were missed by at least one config; the listing is 1,209 passages, 1,811,224 characters. 46 more passages hold a gold span and were left out.

**What the reviewer was shown.** Reviewer `claude-opus-5-5`, one run with a fresh context per sheet, 42 sheets of 30 items (the last has 9) in a seeded random order; each run reported that model id itself. For each item: the query and the passage. Nothing else: not the config or rank that retrieved the passage, the gold span, the category, the item's id, or that controls existed. The instructions are `HOLE_INSTRUCTIONS` in `src/exhibit/holes.py`: one sentence of justification, then whether the passage answers the query (`yes` or `no`; on the subject is not an answer, and unsure means `no`), and for a `yes` a verbatim quote of the sentences that answer it, at most 500 characters. `uv run exhibit hole-sheet --corpus DATA/opinions --sheet N` prints sheet N exactly as it was given.

**Controls**, mixed into the sheets unmarked. A positive control is a passage that holds the query's own gold span, so the right answer is yes: 15 of 15 were answered yes. A negative control is a query with a passage listed for a query of another category, from an opinion the query has no passage or gold span in, so the right answer is no: 15 of 15 were answered no. Neither limit was passed (more than 1 negative accepted, more than 3 positives missed), so the pass ran once.

**Verdicts.** Of the 1,209 listed passages, 91 were answered yes and 1,118 no.

**From a quote to a gold span.** The quote is located in its passage with the quote locator that mining uses (`exhibit.quote_locator`), and the located text is the new gold span. A chunk is relevant when it holds at least half of a gold span, so a span the size of a chunk would favour one chunk size; a quote over 500 characters is therefore not added. Of the 91 quotes: 88 located and short enough, 3 too long, 0 not located, 0 overlapping a gold span the query already had. The 88 then went to the confirmation pass below, which kept 78.

### `hole_review.jsonl`

One JSON object per line, in sheet order:

- `n`: the item's number on the sheets. `sheet`: 1 to 42.
- `id`: the golden item whose query was shown. `opinion_id`, `start`, `end`: the passage shown, as character positions in the opinion's stored text.
- `control`: `null`, `"positive"` or `"negative"`. A negative control also has `passage_of`, the query the passage was listed for.
- `justification`, written before the verdict; `answers`: `yes` or `no`; `quote`, for a yes.
- `span`: `{start, end}` of the located quote in the opinion's stored text, when it was short enough to become a gold span; it became one only if the confirmation pass also said yes. Otherwise a yes on a listed passage has `not_added`: `not located`, `too long` or `overlaps a gold span`. A control never has either.
- `reviewer`: the model id.

## The confirmation pass (2026-12-20)

The first pass moved keyword recall@10 on the tuning split from 0.32 to 0.56, its controls were easy, and at least one of its holes was only on the subject of its query. So every yes was judged a second time, and a hole is kept only if it was confirmed.

**Items.** All 91 passages the first pass answered yes, the 3 with a quote too long to add included. Each is shown as the query and the quoted text between `[[` and `]]` inside the 200 characters of the opinion before and after it, the window the second and third reviews used. Not the whole passage.

**What the reviewer was shown.** Reviewer `claude-opus-5-5`, one run with a fresh context per sheet, 5 sheets of at most 25 items in a seeded random order; each run reported that model id itself. Nothing but the query and the excerpt: not the first verdict or its justification, that the items had been accepted before, or that controls existed. The instructions are `CONFIRM_INSTRUCTIONS` in `src/exhibit/holes.py`: one sentence of justification, then whether the marked text, read as its complete sentences, answers the question asked so that a lawyer who asked it would accept it as the answer. Yes needs the specific point the query asks about; the general rule of the area, a neighbouring rule, or an answer to a broader or narrower question is no, and unsure is no. `uv run exhibit confirmation-sheet --corpus DATA/opinions --sheet N` prints sheet N exactly as it was given.

**Controls**, unmarked.

- 20 hard negative controls. For each of 20 seeded queries: of the passages of its own listing that the first pass answered no, the sentence (60 to 500 characters) that shares the most stemmed non-stopword terms with the query, marked in its context. These are on the subject of the query and should be answered no. **20 of 20 were answered no.**
- 10 positive controls: a seeded tuning query with its own mined gold span marked in its context. **10 of 10 were answered yes.**

The limits set beforehand were more than 3 hard negatives kept or more than 2 positives rejected; neither was passed, so the pass ran once.

**Verdicts.** 81 of the 91 were confirmed and 10 were not. Of the 88 that had a usable span, 78 were confirmed: these are the gold spans added. The 3 too-long quotes were all confirmed and are still not added, because of their length.

| Holes on a tuning query | 0 | 1 | 2 | 3 | 4 | 9 | 19 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Queries | 34 | 18 | 7 | 2 | 3 | 1 | 1 |

The added spans are 41 to 489 characters long, median 265; the mined spans are 72 to 357, median 125. 19 of the 78 holes are in the query's own cited opinion, somewhere other than the mined span; the other 59 are in 46 other opinions.

**Generic queries.** 5 tuning queries now have 5 or more gold spans: q-4340844 (plain error review, 20: all 19 of its holes were confirmed), q-4347153 (how much a sentencing judge must explain, 10: 9 of its 10 holes were confirmed), q-4340230, q-4340435 and q-4342317 (5 each). A query with that many answers in the corpus is a generic question, one that many opinions answer because they restate the same rule. The items were not changed.

### `hole_confirmation.jsonl`

One JSON object per line, in sheet order:

- `n`: the item's number on the sheets. `sheet`: 1 to 5.
- `id`: the golden item whose query was shown. `opinion_id`, `start`, `end`: the marked text.
- `control`: `null`, `"hard-negative"` or `"positive"`.
- `first_n`: the `n` of the row of `hole_review.jsonl` this item comes from: the yes being confirmed, or for a hard negative the rejected passage its sentence is from. A positive control has none.
- `justification`, written before the verdict; `answers`: `yes` or `no`; `reviewer`: the model id.

### Limits of hole filling

- Holes were looked for only where one of these eight configs retrieved a passage in its top 10, and only for the 55 queries some config missed. A passage nothing retrieved is still a hole.
- A merged passage that holds the mined gold span was left out whole. The 46 left out run from 1,850 to 10,500 characters, so text near a mined span was never read for holes.
- The first pass's controls were easy: its positive controls are long passages holding the mined answer and its negative controls are from another area of law. The confirmation pass's hard negatives are the harder test, but each is a sentence picked by word overlap from a passage already judged no, not a passage a careful reader found tempting. 20 of 20 shows the reviewer does not accept text for sharing the query's words.
- The first pass read a sheet of 30 passages in about half a minute, and its share of yes differs between sheets, from 0 of 30 to 6 of 30. Only its yes verdicts were checked again: a hole it missed is still missing.
- The 500-character limit on an added span is the smallest chunk size on the ladder. 15 added spans are over 400 characters. A chunk of 500 characters can still hold half of such a span, but less easily than a larger chunk can, so long added spans lean towards larger chunk sizes.
- Both passes, the three reviews and the drafter are models of the same family.

## Golden set v3

Golden set v2 with the 78 confirmed holes added as gold spans on 32 tuning items. No item was added, removed, re-split or reworded, and every item has `"version": 3`.

- On an item with holes, the mined gold span stays first and has `"source": "mined"`. Each added span follows it with `"source": "hole-filling"`, the first pass's `reviewer` and `justification`, and the confirmation pass's `confirmed_by` and `confirmation` (its justification). A span with no `source` is a mined span.
- The 46 held-out items differ from v2 only in the version number. **Hole filling was done on the tuning split only**, so a tuning query now has more ways to be a hit than a held-out query: tuning numbers are no longer comparable with held-out numbers at the same strictness, and held-out scores are a lower bound (ADR-0002).
- `uv run exhibit golden-set` rebuilds the file from the review records, `hole_review.jsonl` and `hole_confirmation.jsonl`, and a test checks the committed file against that.
- Word overlap is still measured between a query and its mined span, because the query was drafted from that span. `word_overlap.txt` is unchanged.
- The baseline was regenerated for v3. Keyword search at chunk size 1000 over the 112 queries: recall@10 0.2679 on v2 (30 hits), 0.4018 on v3 (45 hits). All 15 new hits are tuning queries; the retrieved chunks are the same.

## The blind re-label (2026-12-20)

20 items were judged a second time to put a number on how consistent the reviewer is. The draw is seeded (`relabel_items` in `src/exhibit/holes.py`) and balanced, 10 first kept and 10 first rejected: from the third review its 4 rejected items and 6 kept ones, judged again with the third review's instructions; from the second review 6 rejected items (all as fragments) and 4 kept ones, judged again with the second review's instructions. Same reviewer model, `claude-opus-5-5`, same limited context as the review that first judged them, in a fresh context that saw no earlier verdict. `uv run exhibit relabel-sheet --corpus DATA/opinions --sheet 1` (or `2`) prints what it was given.

**Self-agreement: 17 of 20 verdicts.** This is the rate at which a model agrees with itself, not agreement with a person. All 10 first kept were kept again; 7 of the 10 first rejected were rejected again. The three that changed, all from reject to keep: q-4342018 and q-4340719 (third review, not answered) and q-6055448 (second review, fragment; the third review had kept it, so it is in the golden set either way). No golden item was changed because of the re-label: q-4342018 stays out of the golden set.

`relabel.jsonl` has one row per item: `n`, `id`, `sheet`, `review` (`second` or `third`), `first_verdict` and `first_reason`, the new answers, `justification`, `verdict` and `reason`, `reviewer`, and `agree`. `docs/results/self-agreement.md` is the same as a table.

A re-label minutes after the review by a model with no memory of it is not the spec's "after a week" for one person: it measures how much a verdict depends on the run, not on forgetting.

## The error analysis labels (2026-12-20)

Every tuning-split query the recommended config fails (11 of 66) has one cause label. The causes, their definitions and their order of precedence are `CAUSES` in `src/exhibit/errors.py` and are printed at the top of `docs/results/error-listing.md`, which is what both passes read. The first pass was `claude-fable-5-2`; the reviewer was `claude-opus-5-5` in a fresh context that did not see the first label. They agreed on 10 of 11, and the reviewer's label stands.

- `error_labels.jsonl` has one row per failure: `id`, `first_label`, `first_justification`, `first_reviewer`, `label` (the reviewer's, which stands), `justification`, `reviewer`, `agree`, and `answered_by` (the ranks of retrieved chunks the reviewer says answer the query) on a golden-set error of that kind. `uv run exhibit record-error-labels` writes it and `uv run exhibit error-analysis` refuses a record that does not label every failure exactly once.
- `error_notes.md` is the prose printed under "Reading the counts" in `docs/results/error-analysis.md`. It is recorded, not computed.
- The three golden-set errors are holes that hole filling missed. They are recorded in the analysis only: the golden set stays at version 3.
