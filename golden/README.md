# The golden set and its two reviews

Both reviews are by a model. No person has checked the items.

| File | What it is |
| --- | --- |
| `candidates.jsonl` | The 200 mined candidates. |
| `review.jsonl` | First review: the drafted query and the decision on every candidate. |
| `review2.jsonl` | Second review: one row per passed item and per decoy. |
| `categories.json` | Category definitions and each golden item's category. |
| `golden_set.jsonl` | The golden set, version 2: 64 golden items. |
| `word_overlap.txt` | Output of `exhibit overlap` for this golden set. |
| `corpus_manifest.json` | The 1,000 opinions of the corpus. Unchanged by the second review. |

## The second review (2026-12-20)

The first reviewer saw the citing sentence and the drafted query next to the gold span, so it could tell what the drafter meant. It rejected 49 of 200 candidates, 48 of them as boilerplate or a fragment. The second review asks whether each passed item holds up without that help.

**Reviewer:** `claude-opus-5-5`, seven runs with a fresh context, one per sheet. Each run reported that model id itself.

**What the reviewer was shown.** A sheet of about 23 numbered items. For each item: the query, and the gold span between `[[` and `]]` inside the 200 characters of the opinion before and after it. Nothing else: not the citing sentence, the quote as the citing opinion wrote it, the names or citations of the cases, the category, the drafted query, the first decision, or the item's id. It was not told the items had passed a review, or that decoys existed. The instructions it followed are `SECOND_INSTRUCTIONS` in `src/exhibit/golden.py`, printed at the top of every sheet; `uv run exhibit second-review-sheet --corpus DATA/opinions --sheet N` prints sheet N exactly as it was given.

**What it reviewed.** All 151 items that passed the first review (the 120 of golden set v1 and the 31 not used), in a seeded random order, plus 10 decoys. A decoy is the query of one golden item with the gold span of an item in a different category, placed on a sheet that holds neither of those items.

**Result.**

| | kept | rejected: fragment | rejected: not-answered | rejected: leak | rejected: generic |
| --- | --- | --- | --- | --- | --- |
| 120 items of golden set v1 | 58 | 57 | 4 | 1 | 0 |
| 31 unused items | 12 | 19 | 0 | 0 | 0 |
| 10 decoys | 0 | 0 | 10 | 0 | 0 |

All ten decoys were rejected as not answered, so the pass was run once. The four items the first review's worker named as borderline (q-4340862, q-4340924, q-4347345, q-6055613) were all rejected.

**Limits.** The sheets were not equally strict: the share kept runs from 6 of 22 on sheet 4 to 15 of 22 on sheet 1, and each sheet was read by a separate run of the same model. The reviewer never chose `generic`. Nearly every rejection is `fragment`: mined gold spans are the words a citing opinion quoted, which often start or stop mid-sentence, and the instructions make any such span a rejection. The decoys show the reviewer notices a span that is about something else; they do not measure whether its `fragment` line is in the right place.

## `review2.jsonl`

One JSON object per line, in sheet order:

- `n`: the item's number on the sheets, all the reviewer saw of its identity. `sheet`: 1 to 7.
- `id`: the golden item id, or `decoy-01` to `decoy-10`. `decoy`: true or false. A decoy also has `query_of` and `span_of`, the items its query and its gold span come from.
- `answered` (`yes`, `partly`, `no`), `specific` (`specific`, `generic`), `standalone` (`standalone`, `fragment`), `leak` (`no`, `yes`): the reviewer's answers, in the order it gave them.
- `justification`: its one sentence, written before the verdict.
- `verdict`: `keep` or `reject`, and for a rejection one `reason`: `not-answered`, `generic`, `fragment` or `leak`. `record-second-review` refuses a verdict that does not follow from the row's own answers.
- `reviewer`: the model id.

## Golden set v2

- The 120 items of v1 minus the 62 the second review rejected: 58 items, each with the id, query, category and split it had in v1.
- That is fewer than 100, so unused items the second review kept were added. There were 12; 6 of them cite an opinion that is not in the corpus, and the corpus is fixed, so the other 6 were added: q-4340292, q-4340904, q-4347171, q-4347224, q-6055076 (civil-procedure) and q-4346020 (constitutional). Their categories were assigned by `claude-fable-5-2` from the definitions in `categories.json`. Each went to the split its category was short of, taken in a seeded order.
- Not added, because their cited opinion is outside the corpus: q-4340372, q-4341068, q-4345577, q-4347472, q-6055363, q-6055417.
- 64 golden items, 35 tuning and 29 held-out. Every item has `"version": 2`, `reviewer` and `second_reviewer`.

| Category | tuning | held-out |
| --- | --- | --- |
| civil-procedure | 6 | 4 |
| commercial | 7 | 6 |
| constitutional | 4 | 4 |
| criminal | 6 | 6 |
| labor-employment | 4 | 2 |
| regulatory | 4 | 1 |
| sentencing-postconviction | 4 | 6 |

The cited opinions of removed items stay in the corpus as distractors.
