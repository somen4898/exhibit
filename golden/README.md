# The golden set and its three reviews

All three reviews are by a model. No person has checked the items.

| File | What it is |
| --- | --- |
| `candidates.jsonl` | The 200 mined candidates. |
| `review.jsonl` | First review: the drafted query and the decision on every candidate. |
| `review2.jsonl` | Second review: one row per passed item and per decoy. |
| `review3.jsonl` | Third review: one row per item the second review rejected as a fragment, and per decoy. |
| `categories.json` | Category definitions and each golden item's category. |
| `golden_set.jsonl` | The golden set, version 2: 112 golden items. |
| `word_overlap.txt` | Output of `exhibit overlap` for this golden set. |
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
