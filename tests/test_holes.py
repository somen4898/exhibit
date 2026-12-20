"""Hole filling and the blind re-label, on the fixture corpus, and the committed records."""

from pathlib import Path

import pytest

from exhibit.__main__ import main
from exhibit.evaluate import Config, load_corpus, load_golden_set
from exhibit.golden import build_golden_set, read_jsonl, word_overlap, write_jsonl
from exhibit.report import HOLE_NOTE, ladder_report
from exhibit.holes import (
    CONFIRM_INSTRUCTIONS, CONFIRM_POSITIVES, HARD_NEGATIVES, confirmation_items, confirmation_tally, record_confirmation,
    render_confirmation_sheet, sentences,
    CONTROLS, HOLE_INSTRUCTIONS, MAX_SPAN, RELABEL, hole_items, hole_listing, record_holes, record_relabel,
    relabel_items, relabel_results, render_hole_sheet, tally,
)

ROOT = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures"
CORPUS = load_corpus(FIXTURES / "corpus")
GOLDEN_SET = load_golden_set(FIXTURES / "golden_set.jsonl")
MARLOW = "marlow-v-quill"


def result(**queries):
    """A hand-made evaluate result: each query's top results as (opinion id, start, end, relevant)."""
    return {"queries": [
        {"id": id, "recall@10": float(any(chunk[3] for chunk in chunks)),
         "results": [dict(zip(("opinion_id", "start", "end", "relevant"), chunk)) for chunk in chunks]}
        for id, chunks in queries.items()
    ]}


def test_listing_pools_the_configs_merges_overlapping_chunks_and_leaves_out_what_holds_the_gold_span():
    # tainted-evidence (gold span 262 to 334 of State v. Pemberton) is missed by the first config only.
    small = result(**{"tainted-evidence": [(MARLOW, 0, 200, False), ("state-v-pemberton", 0, 200, False)],
                      "balloon-warrant": [("state-v-pemberton", 0, 200, True)]})
    large = result(**{"tainted-evidence": [(MARLOW, 100, 400, False), ("state-v-pemberton", 200, 363, True),
                                           ("harbor-v-finch", 0, 100, False)],
                      "balloon-warrant": [("state-v-pemberton", 0, 363, True), (MARLOW, 0, 200, False)]})

    listing, held = hole_listing([small, large], GOLDEN_SET)

    # No config missed balloon-warrant, so it is not listed. The two Marlow chunks are one stretch of text.
    assert listing == [
        {"id": "tainted-evidence", "opinion_id": "harbor-v-finch", "start": 0, "end": 100},
        {"id": "tainted-evidence", "opinion_id": MARLOW, "start": 0, "end": 400},
        {"id": "tainted-evidence", "opinion_id": "state-v-pemberton", "start": 0, "end": 200},
    ]
    assert held == [{"id": "tainted-evidence", "opinion_id": "state-v-pemberton", "start": 200, "end": 363}]


def passage(id, opinion_id, start=0, end=150):
    return {"id": id, "opinion_id": opinion_id, "start": start, "end": end}


LISTING = [
    passage("tainted-evidence", MARLOW), passage("tainted-evidence", "harbor-v-finch"),
    passage("late-delivery-damages", "in-re-tidewater-lofts"), passage("late-delivery-damages", "state-v-pemberton"),
]
HELD = [passage("tainted-evidence", "state-v-pemberton", 200, 363), passage("late-delivery-damages", MARLOW, 150, 455)]


def test_review_items_are_every_listed_passage_and_unmarked_controls_of_both_kinds():
    items = hole_items(LISTING, HELD, GOLDEN_SET, per_sheet=3, controls=2)

    assert [item["n"] for item in items] == list(range(1, 9))
    assert [item["sheet"] for item in items] == [1, 1, 1, 2, 2, 2, 3, 3]
    listed = [{key: item[key] for key in ("id", "opinion_id", "start", "end")} for item in items if not item["control"]]
    assert sorted(listed, key=str) == sorted(LISTING, key=str)
    assert sorted((item["id"], item["opinion_id"]) for item in items if item["control"] == "positive") == [
        ("late-delivery-damages", MARLOW), ("tainted-evidence", "state-v-pemberton")]
    # A negative control is a passage listed for a query of the other category, from an opinion new to the query.
    negative = [item for item in items if item["control"] == "negative"]
    assert sorted(item["id"] for item in negative) == ["late-delivery-damages", "tainted-evidence"]
    for item in negative:
        assert item["passage_of"] != item["id"]
        assert (item["id"], item["opinion_id"]) in [("tainted-evidence", "in-re-tidewater-lofts"),
                                                    ("late-delivery-damages", "harbor-v-finch")]
    assert hole_items(LISTING, HELD, GOLDEN_SET, per_sheet=3, controls=2) == items  # seeded


def test_hole_sheet_shows_the_query_and_the_passage_and_nothing_else_about_the_item():
    items = hole_items(LISTING, HELD, GOLDEN_SET, controls=2)

    sheet = render_hole_sheet(items, GOLDEN_SET, FIXTURES / "corpus")

    assert sheet.startswith(HOLE_INSTRUCTIONS)
    body = sheet[len(HOLE_INSTRUCTIONS):]
    assert body.count("## Item ") == 8
    assert f"<<<\n{CORPUS[MARLOW][:150]}\n>>>" in body
    assert "**Query:** Can unlawfully obtained proof be relied on in court?" in body
    for hidden in ("tainted-evidence", "control", "positive", "negative", "rule", "holding", MARLOW, "[["):
        assert hidden not in body


ITEMS = [
    {"n": 1, "sheet": 1, **passage("late-delivery-damages", "in-re-tidewater-lofts", 0, 314), "control": None},
    {"n": 2, "sheet": 1, **passage("late-delivery-damages", MARLOW, 100, 455), "control": "positive"},
    {"n": 3, "sheet": 1, **passage("late-delivery-damages", MARLOW, 0, 200), "control": None},
    {"n": 4, "sheet": 1, **passage("tainted-evidence", "harbor-v-finch", 0, 357), "control": "negative",
     "passage_of": "late-delivery-damages"},
]
QUOTE = CORPUS["in-re-tidewater-lofts"][140:230]


def answers(*verdicts):
    return [{"n": n, "justification": f"Reason {n}.", "answers": "yes" if quote else "no"} | ({"quote": quote} if quote else {})
            for n, quote in enumerate(verdicts, start=1)]


def test_a_located_quote_becomes_the_span_and_other_quotes_say_why_they_were_not_added():
    rows = record_holes(ITEMS, answers(QUOTE, CORPUS[MARLOW][170:300], CORPUS[MARLOW][150:200], None),
                        GOLDEN_SET, CORPUS, "reviewer-model")

    assert rows[0] == ITEMS[0] | {"justification": "Reason 1.", "answers": "yes", "quote": QUOTE,
                                  "span": {"start": 140, "end": 230}, "reviewer": "reviewer-model"}
    assert "span" not in rows[1] and "not_added" not in rows[1]  # a control is never added
    assert rows[2]["not_added"] == "overlaps a gold span"  # the mined span is 161 to 304
    assert rows[3]["answers"] == "no" and "quote" not in rows[3]

    not_located = record_holes(ITEMS, answers("Words the passage does not have.", None, None, None), GOLDEN_SET, CORPUS, "m")
    assert not_located[0]["not_added"] == "not located" and "span" not in not_located[0]
    long_corpus = CORPUS | {"in-re-tidewater-lofts": "A deposit. " + "x" * MAX_SPAN + " end."}
    too_long = record_holes([ITEMS[0] | {"end": MAX_SPAN + 20}], answers("x" * MAX_SPAN + " end."), GOLDEN_SET, long_corpus, "m")
    assert too_long[0]["not_added"] == "too long"

    assert tally(rows) == [
        "listed passages: 2, yes 2, no 0",
        "holes added as gold spans: 1 on 1 queries",
        "quotes not added, not located: 0",
        "quotes not added, too long: 0",
        "quotes not added, overlaps a gold span: 1",
        "positive controls answered yes: 1 of 1",
        "negative controls answered no: 1 of 1",
    ]


@pytest.mark.parametrize("bad", [
    [{"n": 1, "justification": "J.", "answers": "maybe"}],
    [{"n": 1, "justification": "J.", "answers": "yes"}],
    [{"n": 1, "justification": "J.", "answers": "no", "quote": "A quote."}],
    [{"n": 1, "justification": "", "answers": "no"}],
    [],
    [{"n": 1, "justification": "J.", "answers": "no"}] * 2,
    [{"n": 9, "justification": "J.", "answers": "no"}],
])
def test_an_unusable_hole_answer_is_refused(bad):
    with pytest.raises(ValueError):
        record_holes(ITEMS[:1], bad, GOLDEN_SET, CORPUS, "m")


def golden_inputs():
    from test_golden import passed, second_review

    candidates, rows, categories = passed(30)
    return candidates, rows, categories, second_review(rows, categories)


def hole(id, **extra):
    return {"n": 1, "id": id, "opinion_id": MARLOW, "control": None, "answers": "yes", "justification": "It says so.",
            "reviewer": "reviewer-model", **extra}


def test_a_hole_is_added_after_the_mined_span_with_its_provenance_and_every_item_becomes_version_3():
    candidates, rows, categories, second = golden_inputs()
    before = build_golden_set(candidates, rows, categories, second)
    tuning = next(item["id"] for item in before if item["split"] == "tuning")
    record = [hole(tuning, span={"start": 10, "end": 90}), hole(tuning, not_added="not located"),
              hole(tuning, control="positive")]

    after = build_golden_set(candidates, rows, categories, second, hole_review=record)

    assert {item["version"] for item in after} == {3}
    for old, new in zip(before, after):
        if new["id"] == tuning:
            assert new["gold_spans"] == [
                old["gold_spans"][0] | {"source": "mined"},
                {"opinion_id": MARLOW, "start": 10, "end": 90, "source": "hole-filling", "reviewer": "reviewer-model",
                 "justification": "It says so."},
            ]
        assert {**new, "version": old["version"], "gold_spans": old["gold_spans"]} == old or new["id"] == tuning

    held_out = next(item["id"] for item in before if item["split"] == "held-out")
    with pytest.raises(ValueError, match="only be filled on a tuning item"):
        build_golden_set(candidates, rows, categories, second, hole_review=[hole(held_out, span={"start": 10, "end": 90})])


def test_word_overlap_compares_the_query_with_its_mined_span_only():
    with_hole = [GOLDEN_SET[3] | {"gold_spans": [
        GOLDEN_SET[3]["gold_spans"][0] | {"source": "mined"},
        {"opinion_id": MARLOW, "start": 0, "end": 455, "source": "hole-filling"},
    ]}]

    assert word_overlap(with_hole, CORPUS)["overlap"] == word_overlap(GOLDEN_SET[3:], CORPUS)["overlap"]


def test_the_report_scores_each_config_with_and_without_the_added_spans_and_says_tuning_only(tmp_path):
    golden_set = [item | {"version": 3, "split": "tuning"} for item in GOLDEN_SET]
    ladder = [("keyword", Config(200, "keyword"), ()), ("null run", Config(200, "null"), ("keyword",))]
    assert "Hole filling" not in ladder_report(ladder, golden_set, CORPUS, "abc123", cache_dir=tmp_path)

    # Keyword search misses tainted-evidence and returns the last chunk of Marlow v. Quill for it.
    golden_set[3] = golden_set[3] | {"gold_spans": [
        golden_set[3]["gold_spans"][0] | {"source": "mined"},
        {"opinion_id": MARLOW, "start": 360, "end": 440, "source": "hole-filling"},
    ]}
    report = ladder_report(ladder, golden_set, CORPUS, "abc123", cache_dir=tmp_path)

    assert HOLE_NOTE in report
    assert "1 gold spans on 1 tuning queries were added by hole filling." in report
    assert "0 tuning queries have 5 or more gold spans" in report
    assert "| keyword | 0.7500 | 1.0000 | 1 |" in report
    assert "| null run | 0.0000 | 0.0000 | 0 |" in report


TUNING = [item | {"split": "tuning"} for item in GOLDEN_SET]
LAMPS = "late-delivery-damages"
FIRST_PASS = [
    {"n": 1, **passage(LAMPS, "in-re-tidewater-lofts", 0, 314), "control": None, "answers": "yes", "quote": QUOTE,
     "span": {"start": 140, "end": 230}},
    {"n": 2, **passage(LAMPS, "harbor-v-finch", 0, 357), "control": None, "answers": "yes",
     "quote": CORPUS["harbor-v-finch"][30:160], "not_added": "too long"},
    {"n": 3, **passage(LAMPS, "state-v-pemberton", 0, 363), "control": None, "answers": "no"},
    {"n": 4, **passage(LAMPS, MARLOW, 0, 160), "control": None, "answers": "no"},
    {"n": 5, **passage(LAMPS, MARLOW, 100, 455), "control": "positive", "answers": "yes", "quote": "Any."},
]


def test_sentences_end_at_a_period_but_not_after_an_abbreviation():
    text = CORPUS[MARLOW][:160]

    assert [text[start:end] for start, end in sentences(text)] == [
        "Marlow v. Quill Lampworks.",
        "Marlow ordered forty lighthouse lamps from Quill for the Saltmarsh beacon, and Quill brought them eleven weeks "
        "after the agreed date.",
    ]


def test_confirmation_asks_about_every_yes_and_about_hard_negative_and_positive_controls():
    items = confirmation_items(FIRST_PASS, TUNING, CORPUS, per_sheet=3, positives=2)

    assert [(item["n"], item["sheet"]) for item in items] == [(1, 1), (2, 1), (3, 1), (4, 2), (5, 2)]
    by_kind = {kind: [item for item in items if item["control"] == kind] for kind in (None, "hard-negative", "positive")}
    # Both yes verdicts, the one whose quote was too long to add as well, each with the quote marked.
    assert sorted((item["first_n"], item["opinion_id"], item["start"], item["end"]) for item in by_kind[None]) == [
        (1, "in-re-tidewater-lofts", 140, 230), (2, "harbor-v-finch", 30, 160)]
    # Of the query's two rejected passages, the sentence that shares the most terms with the query: lighthouse, lamps, Quill.
    start = CORPUS[MARLOW].index("Marlow ordered")
    assert [(item["id"], item["first_n"], item["opinion_id"], item["start"], item["end"]) for item in by_kind["hard-negative"]] == [
        (LAMPS, 4, MARLOW, start, 160)]
    assert all({key: item[key] for key in ("opinion_id", "start", "end")} == GOLDEN_SET[[g["id"] for g in GOLDEN_SET].index(item["id"])]["gold_spans"][0]
               for item in by_kind["positive"]) and len(by_kind["positive"]) == 2
    assert confirmation_items(FIRST_PASS, TUNING, CORPUS, per_sheet=3, positives=2) == items

    sheet = render_confirmation_sheet(items, TUNING, CORPUS)
    assert sheet.startswith(CONFIRM_INSTRUCTIONS) and sheet.count("## Item ") == 5
    body = sheet[len(CONFIRM_INSTRUCTIONS):]
    assert f"{CORPUS['in-re-tidewater-lofts'][:140]}[[{QUOTE}]]{CORPUS['in-re-tidewater-lofts'][230:]}" in body
    for hidden in (LAMPS, "control", "positive", "negative", "holding", MARLOW, "first"):
        assert hidden not in body


def test_the_confirmation_record_keeps_every_answer_and_counts_the_controls():
    items = confirmation_items(FIRST_PASS, TUNING, CORPUS, positives=2)
    said = [{"n": item["n"], "justification": "J.", "answers": "no" if item["control"] == "hard-negative" else "yes"} for item in items]

    rows = record_confirmation(items, said, "m")

    assert rows[0] == items[0] | {"justification": "J.", "answers": said[0]["answers"], "reviewer": "m"}
    assert confirmation_tally(rows) == [
        "yes verdicts of the hole review answered yes: 2 of 2",
        "hard negative controls answered no: 1 of 1",
        "positive controls answered yes: 2 of 2",
    ]
    for bad in (said[1:], said + said[:1], [said[0] | {"answers": "maybe"}, *said[1:]], [said[0] | {"justification": ""}, *said[1:]]):
        with pytest.raises(ValueError):
            record_confirmation(items, bad, "m")


def test_only_a_confirmed_hole_is_added_and_it_names_both_reviews():
    candidates, rows, categories, second = golden_inputs()
    tuning = next(item["id"] for item in build_golden_set(candidates, rows, categories, second) if item["split"] == "tuning")
    record = [hole(tuning, span={"start": 10, "end": 90}), hole(tuning, span={"start": 100, "end": 190}) | {"n": 2}]
    confirmation = [
        {"first_n": 1, "control": None, "answers": "yes", "justification": "It does.", "reviewer": "confirming-model"},
        {"first_n": 2, "control": None, "answers": "no", "justification": "A neighbouring rule.", "reviewer": "confirming-model"},
        {"first_n": 2, "control": "hard-negative", "answers": "yes", "justification": "X.", "reviewer": "confirming-model"},
    ]

    after = build_golden_set(candidates, rows, categories, second, hole_review=record, hole_confirmation=confirmation)

    (item,) = [item for item in after if item["id"] == tuning]
    assert item["gold_spans"][1:] == [
        {"opinion_id": MARLOW, "start": 10, "end": 90, "source": "hole-filling", "reviewer": "reviewer-model",
         "justification": "It says so.", "confirmed_by": "confirming-model", "confirmation": "It does."}]
    assert {item["version"] for item in after} == {3}
    with pytest.raises(ValueError, match="a yes with no confirmation"):
        build_golden_set(candidates, rows, categories, second, hole_review=record, hole_confirmation=confirmation[:1])


def reviewed(kept, rejected, reason):
    return [{"id": f"q-{reason}-{n}", "decoy": False, "verdict": "keep" if n < kept else "reject"}
            | ({} if n < kept else {"reason": reason}) for n in range(kept + rejected)]


SECOND = reviewed(30, 30, "fragment") + [{"id": "decoy-01", "decoy": True, "verdict": "reject", "reason": "not-answered"}]
THIRD = [row | {"id": row["id"].replace("fragment", "not-answered")} for row in reviewed(26, 4, "not-answered")]
SECOND += [{"id": row["id"], "decoy": False, "verdict": "reject", "reason": "fragment"} for row in THIRD]


def test_the_re_label_draws_20_items_balanced_between_kept_and_rejected_and_no_decoy():
    items = relabel_items(SECOND, THIRD)

    assert [item["n"] for item in items] == list(range(1, RELABEL + 1))
    assert len({item["id"] for item in items}) == RELABEL and not any(item["id"].startswith("decoy") for item in items)
    counts = {(item["sheet"], item["review"], item["first_verdict"]): 0 for item in items}
    for item in items:
        counts[item["sheet"], item["review"], item["first_verdict"]] += 1
    # All 4 of the third review's rejections, then kept items; the second review's sheet restores the balance.
    assert counts == {(1, "third", "reject"): 4, (1, "third", "keep"): 6, (2, "second", "reject"): 6, (2, "second", "keep"): 4}
    assert all(item["first_reason"] == "not-answered" for item in items if (item["sheet"], item["first_verdict"]) == (1, "reject"))
    assert relabel_items(SECOND, THIRD) == items


def test_the_re_label_record_sets_each_new_verdict_beside_the_first_and_counts_agreement():
    items = relabel_items(SECOND, THIRD)
    keep3 = {"answered": "yes", "leak": "no", "justification": "J.", "verdict": "keep"}
    keep2 = keep3 | {"specific": "specific", "standalone": "standalone"}

    rows = record_relabel(items, [{"n": item["n"]} | (keep3 if item["sheet"] == 1 else keep2) for item in items], "m")

    assert [row["agree"] for row in rows] == [item["first_verdict"] == "keep" for item in items]
    assert rows[0] == items[0] | keep3 | {"reviewer": "m", "agree": rows[0]["agree"]}
    results = relabel_results(rows, [{"id": rows[0]["id"]}])
    assert "**Self-agreement: 10 of 20 verdicts.**" in results
    assert "a model agrees with itself" in results and "human" not in results
    assert "First verdict keep: 10 of 10 agree." in results and "First verdict reject: 0 of 10 agree." in results
    with pytest.raises(ValueError):
        record_relabel(items, [{"n": 1} | keep3], "m")


def test_hole_commands_print_a_sheet_and_write_the_record(tmp_path, capsys):
    listing, record = tmp_path / "listing.jsonl", tmp_path / "record.jsonl"
    write_jsonl(listing, ITEMS)
    write_jsonl(tmp_path / "answers.jsonl", answers(QUOTE, CORPUS[MARLOW][170:300], None, None))
    common = ["--corpus", str(FIXTURES / "corpus"), "--golden-set", str(FIXTURES / "golden_set.jsonl"), "--listing", str(listing)]

    main(["hole-sheet", "--sheet", "1", *common])
    assert capsys.readouterr().out.count("## Item ") == 4
    main(["record-holes", "--answers", str(tmp_path / "answers.jsonl"), "--reviewer", "m", "--out", str(record), *common])

    assert "holes added as gold spans: 1 on 1 queries" in capsys.readouterr().out
    assert [row.get("span") for row in read_jsonl(record)] == [{"start": 140, "end": 230}, None, None, None]
    # The record has everything the listing had, so a sheet can be printed again from it.
    main(["hole-sheet", "--sheet", "1", *common[:4], "--listing", str(record)])
    assert capsys.readouterr().out.count("## Item ") == 4


# The committed records.

def test_committed_hole_review_record_has_its_controls_and_only_passage_sized_spans_on_tuning_items():
    record = read_jsonl(ROOT / "golden/hole_review.jsonl")
    golden_set = {item["id"]: item for item in load_golden_set(ROOT / "golden/golden_set.jsonl")}

    assert [row["n"] for row in record] == list(range(1, len(record) + 1))
    assert [sum(row["control"] == kind for row in record) for kind in ("positive", "negative")] == [CONTROLS, CONTROLS]
    assert {row["reviewer"] for row in record}.isdisjoint({item["drafter"] for item in golden_set.values()})
    spans = [row for row in record if "span" in row]
    assert spans and all(golden_set[row["id"]]["split"] == "tuning" and not row["control"] for row in spans)
    assert all(0 < row["span"]["end"] - row["span"]["start"] <= MAX_SPAN for row in spans)
    confirmation = read_jsonl(ROOT / "golden/hole_confirmation.jsonl")
    assert [sum(row["control"] == kind for row in confirmation) for kind in ("hard-negative", "positive")] == [
        HARD_NEGATIVES, CONFIRM_POSITIVES]
    asked = {row["first_n"]: row for row in confirmation if not row["control"]}
    assert set(asked) == {row["n"] for row in record if row["answers"] == "yes" and not row["control"]}
    added = [span for item in golden_set.values() for span in item["gold_spans"] if span.get("source") == "hole-filling"]
    assert len(added) == sum(asked[row["n"]]["answers"] == "yes" for row in spans)
    assert all(span["confirmed_by"] and span["confirmation"] for span in added)
    for item in golden_set.values():
        if item["split"] == "held-out":
            assert len(item["gold_spans"]) == 1 and "source" not in item["gold_spans"][0]


def test_committed_re_label_record_is_the_seeded_draw_and_its_results_file_is_current():
    rows = read_jsonl(ROOT / "golden/relabel.jsonl")
    items = relabel_items(read_jsonl(ROOT / "golden/review2.jsonl"), read_jsonl(ROOT / "golden/review3.jsonl"))

    assert len(rows) == RELABEL
    assert [{key: row[key] for key in item} for row, item in zip(rows, items)] == items
    results = relabel_results(rows, load_golden_set(ROOT / "golden/golden_set.jsonl"))
    assert (ROOT / "docs/results/self-agreement.md").read_text() == results
    assert f"{sum(row['agree'] for row in rows)} of {RELABEL}" in (ROOT / "golden/README.md").read_text()
