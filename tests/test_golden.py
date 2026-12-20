"""The golden set operations, on the fixture corpus, and the committed golden set and corpus manifest."""

import json
import os
from collections import Counter
from pathlib import Path

import pytest

from exhibit.__main__ import main
from exhibit.evaluate import load_corpus, load_golden_set, manifest_hash
from exhibit.golden import (
    DECOYS, MAX_ITEMS, MIN_ITEMS, SHEETS, THIRD_ANSWERS, THIRD_DECOYS, THIRD_INSTRUCTIONS, THIRD_SHEETS,
    build_golden_set, corpus_manifest, read_jsonl, record_review, record_second_review, render_second_sheet,
    render_sheet, second_review_items, third_review_items, word_overlap,
)

ROOT = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures"
CORPUS = load_corpus(FIXTURES / "corpus")


def candidate(citing_opinion, cited_opinion="state-v-pemberton", start=262, end=334):
    text = CORPUS[cited_opinion]
    return {
        "citing_opinion": citing_opinion, "citing_sentence": f"Sentence of opinion {citing_opinion}.",
        "cited_opinion": cited_opinion, "start": start, "end": end,
        "context_before": text[max(0, start - 20):start], "context_after": text[end:end + 20],
    }


def test_sheet_shows_the_citing_sentence_the_gold_span_in_context_and_the_note():
    sheet = render_sheet([candidate("7")], FIXTURES / "corpus", {"q-7": "**Drafted query:** Is tainted proof usable?"})
    assert "## q-7" in sheet
    assert "Sentence of opinion 7." in sheet
    assert (
        " untaxed marmalade. [[Evidence gathered in breach of that requirement cannot be used at trial.]]"
        " The conviction is s"
    ) in sheet
    assert "**Drafted query:** Is tainted proof usable?" in sheet


def review(decisions, candidates=None):
    candidates = candidates or [candidate(str(n)) for n in range(1, len(decisions) + 1)]
    drafts = [{"id": f"q-{c['citing_opinion']}", "query": f"Draft {c['citing_opinion']}?"} for c in candidates]
    decisions = [{"id": draft["id"], **decision} for draft, decision in zip(drafts, decisions)]
    return record_review(candidates, drafts, decisions, "drafting-model", "reviewing-model")


def test_review_record_keeps_every_decision_with_its_draft_and_both_model_ids():
    rows = review([
        {"decision": "accepted"},
        {"decision": "reworded", "query": "Better 2?", "note": "named the parties"},
        {"decision": "rejected", "reason": "boilerplate"},
    ])
    models = {"drafter": "drafting-model", "reviewer": "reviewing-model"}
    assert rows == [
        {"id": "q-1", "decision": "accepted", "draft": "Draft 1?", "query": "Draft 1?", **models},
        {"id": "q-2", "decision": "reworded", "draft": "Draft 2?", "query": "Better 2?", "note": "named the parties", **models},
        {"id": "q-3", "decision": "rejected", "draft": "Draft 3?", "reason": "boilerplate", **models},
    ]


@pytest.mark.parametrize("decision", [
    {"decision": "rejected"},  # no reason
    {"decision": "rejected", "reason": "did not like it"},
    {"decision": "reworded"},  # no new query
    {"decision": "reworded", "query": "Draft 1?"},  # the draft again
    {"decision": "approved"},
])
def test_unusable_decision_is_refused(decision):
    with pytest.raises(ValueError, match="q-1"):
        review([decision])


def test_candidate_without_a_decision_is_refused():
    with pytest.raises(ValueError, match="q-9"):
        review([{"decision": "accepted"}], candidates=[candidate("1"), candidate("9")])


def test_when_too_many_are_accepted_a_fixed_random_subset_is_used():
    decisions = [{"decision": "accepted"}] * (MAX_ITEMS + 10) + [{"decision": "rejected", "reason": "fragment"}]
    rows = review(decisions)
    assert Counter(row.get("used") for row in rows) == {True: MAX_ITEMS, False: 10, None: 1}
    assert rows == review(decisions)
    unused = {row["id"] for row in rows if row.get("used") is False}
    golden_set = build_golden_set(
        [candidate(str(n)) for n in range(1, len(decisions) + 1)], rows,
        {"definitions": {"rule": "States a rule."}, "items": {row["id"]: "rule" for row in rows}},
    )
    assert len(golden_set) == MAX_ITEMS and not unused & {item["id"] for item in golden_set}


def test_golden_set_holds_accepted_items_split_60_40_within_each_category():
    rows = review([{"decision": "accepted"}] * 15 + [{"decision": "rejected", "reason": "vague"}])
    categories = {
        "definitions": {"rule": "States a rule.", "holding": "Decides a dispute."},
        "items": {f"q-{n}": "rule" if n <= 10 else "holding" for n in range(1, 16)},
    }
    golden_set = build_golden_set([candidate(str(n)) for n in range(1, 17)], rows, categories)

    assert Counter((item["category"], item["split"]) for item in golden_set) == {
        ("rule", "tuning"): 6, ("rule", "held-out"): 4, ("holding", "tuning"): 3, ("holding", "held-out"): 2,
    }
    assert {key: value for key, value in golden_set[0].items() if key != "split"} == {
        "id": "q-1", "version": 1, "query": "Draft 1?", "category": "rule",
        "gold_spans": [{"opinion_id": "state-v-pemberton", "start": 262, "end": 334}],
        "citing_opinion": "1", "review": "accepted", "drafter": "drafting-model", "reviewer": "reviewing-model",
    }


def passed(count, categories=("rule", "holding")):
    """A review record of `count` accepted candidates and one rejected, and their categories, dealt in turn."""
    candidates = [candidate(str(n)) for n in range(1, count + 2)]
    rows = review([{"decision": "accepted"}] * count + [{"decision": "rejected", "reason": "vague"}], candidates)
    return candidates, rows, {
        "definitions": {category: "Defined." for category in categories},
        "items": {f"q-{n}": categories[n % len(categories)] for n in range(1, count + 1) if rows[n - 1].get("used", True)},
    }


def test_second_review_asks_about_every_passed_item_once_and_about_decoys_from_two_categories():
    _, rows, categories = passed(40)
    items = second_review_items(rows, categories)

    assert items == second_review_items(rows, categories)
    assert [item["n"] for item in items] == list(range(1, 40 + DECOYS + 1))
    assert sorted(item["id"] for item in items if not item["decoy"]) == sorted(f"q-{n}" for n in range(1, 41))
    assert all(item["query_of"] == item["span_of"] == item["id"] for item in items if not item["decoy"])
    decoys = [item for item in items if item["decoy"]]
    assert len(decoys) == DECOYS
    sheet = {item["id"]: item["sheet"] for item in items}
    for decoy in decoys:
        assert categories["items"][decoy["query_of"]] != categories["items"][decoy["span_of"]]
        # The same query or span twice on one sheet would give the decoy away.
        assert decoy["sheet"] not in (sheet[decoy["query_of"]], sheet[decoy["span_of"]])
    assert {item["sheet"] for item in items} == set(range(1, SHEETS + 1))


def test_second_review_sheet_shows_the_query_and_the_marked_gold_span_and_nothing_else_about_the_item():
    candidates, rows, categories = passed(40)
    items = second_review_items(rows, categories)
    sheet = render_second_sheet([item for item in items if item["sheet"] == 2], candidates, rows, FIXTURES / "corpus")

    assert sheet.count("\n## Item ") == sum(item["sheet"] == 2 for item in items)
    first = next(item for item in items if item["sheet"] == 2)
    assert f"## Item {first['n']}\n\n**Query:** Draft {first['query_of'][2:]}?" in sheet
    assert (
        " untaxed marmalade. [[Evidence gathered in breach of that requirement cannot be used at trial.]]"
        " The conviction is s"
    ) in sheet
    for hidden in ("Sentence of opinion", "q-", "decoy", "holding", "pemberton", "accepted", "drafting-model"):
        assert hidden not in sheet


KEEP = {"answered": "yes", "specific": "specific", "standalone": "standalone", "leak": "no",
        "justification": "States the rule asked for.", "verdict": "keep"}


def second_review(rows, categories, rejected=(), fragments=()):
    items = second_review_items(rows, categories)
    answers = [
        {"n": item["n"], **KEEP} | (
            {"answered": "no", "verdict": "reject", "reason": "not-answered"}
            if item["decoy"] or item["id"] in rejected else
            {"standalone": "fragment", "verdict": "reject", "reason": "fragment"} if item["id"] in fragments else {}
        )
        for item in items
    ]
    return record_second_review(items, answers, "second-model")


def third_review(rows, second, categories, rejected=()):
    items = third_review_items(rows, second, categories)
    answers = [
        {"n": item["n"], "answered": "yes", "leak": "no", "justification": "The sentence answers it.", "verdict": "keep"}
        | ({"answered": "partly", "verdict": "reject", "reason": "not-answered"}
           if item["decoy"] or item["id"] in rejected else {})
        for item in items
    ]
    return record_second_review(items, answers, "third-model", THIRD_ANSWERS)


FRAGMENTS = {f"q-{n}" for n in range(1, 31)}


def test_third_review_asks_about_the_fragments_and_about_decoys_spread_evenly_over_the_sheets():
    candidates, rows, categories = passed(40)
    second = second_review(rows, categories, rejected={"q-35"}, fragments=FRAGMENTS)
    items = third_review_items(rows, second, categories)

    assert items == third_review_items(rows, second, categories)
    assert {item["id"] for item in items if not item["decoy"]} == FRAGMENTS
    decoys = [item for item in items if item["decoy"]]
    assert Counter(decoy["sheet"] for decoy in decoys) == {sheet: THIRD_DECOYS // THIRD_SHEETS for sheet in range(1, THIRD_SHEETS + 1)}
    sheet = {item["id"]: item["sheet"] for item in items}
    sources = [id for decoy in decoys for id in (decoy["query_of"], decoy["span_of"])]
    assert len(set(sources)) == 2 * THIRD_DECOYS and set(sources) <= FRAGMENTS  # no item is used twice
    for decoy in decoys:
        assert categories["items"][decoy["query_of"]] != categories["items"][decoy["span_of"]]
        assert decoy["sheet"] not in (sheet[decoy["query_of"]], sheet[decoy["span_of"]])

    text = render_second_sheet(items, candidates, rows, FIXTURES / "corpus", THIRD_INSTRUCTIONS)
    assert "complete sentence or sentences that contain the marked text" in text
    assert text.count("\n## Item ") == 30 + THIRD_DECOYS
    for hidden in ("Sentence of opinion", "q-", "decoy", "fragment", "standalone", "second-model"):
        assert hidden not in text

    record = third_review(rows, second, categories, rejected={"q-2"})
    by_id = {row["id"]: row for row in record}
    assert {key: value for key, value in by_id["q-2"].items() if key not in ("n", "sheet")} == {
        "id": "q-2", "decoy": False, "answered": "partly", "leak": "no", "justification": "The sentence answers it.",
        "verdict": "reject", "reason": "not-answered", "reviewer": "third-model",
    }


def test_a_fragment_the_third_review_keeps_stays_in_the_golden_set_and_says_how_it_passed():
    candidates, rows, categories = passed(MIN_ITEMS + 10)
    v1 = {item["id"]: item for item in build_golden_set(candidates, rows, categories)}
    second = second_review(rows, categories, rejected={"q-35"}, fragments=FRAGMENTS)
    third = third_review(rows, second, categories, rejected={"q-2"})

    golden_set = {item["id"]: item for item in build_golden_set(candidates, rows, categories, second, None, third)}
    assert set(v1) - set(golden_set) == {"q-2", "q-35"}
    assert golden_set["q-1"] == v1["q-1"] | {
        "version": 2, "second_review": "fragment", "second_reviewer": "second-model",
        "third_review": "kept", "third_reviewer": "third-model",
    }
    assert golden_set["q-40"] == v1["q-40"] | {"version": 2, "second_review": "kept", "second_reviewer": "second-model"}

    with pytest.raises(ValueError, match="q-7"):
        build_golden_set(candidates, rows, categories, second, None, [row for row in third if row["id"] != "q-7"])


def test_second_review_record_keeps_the_answers_the_verdict_and_what_each_row_was():
    _, rows, categories = passed(40)
    record = second_review(rows, categories, rejected={"q-3"})
    by_id = {row["id"]: row for row in record}

    assert len(record) == 40 + DECOYS
    assert {key: value for key, value in by_id["q-3"].items() if key not in ("n", "sheet")} == {
        "id": "q-3", "decoy": False, **KEEP, "answered": "no", "verdict": "reject", "reason": "not-answered",
        "reviewer": "second-model",
    }
    assert "reason" not in by_id["q-4"] and by_id["q-4"]["verdict"] == "keep"
    decoy = by_id["decoy-01"]
    assert decoy["decoy"] and decoy["query_of"] != decoy["span_of"]


@pytest.mark.parametrize("answer", [
    {"answered": "partly"},  # kept although only partly answered
    {"specific": "generic"},  # kept although generic
    {"standalone": "fragment"},
    {"leak": "yes"},
    {"verdict": "reject"},  # no reason
    {"verdict": "reject", "reason": "fragment"},  # the reason contradicts its own answer
    {"verdict": "reject", "reason": "boilerplate", "answered": "no"},
    {"answered": "maybe"},
    {"justification": ""},
])
def test_second_review_answer_whose_verdict_does_not_follow_from_its_answers_is_refused(answer):
    _, rows, categories = passed(40)
    items = second_review_items(rows, categories)
    answers = [{"n": item["n"], **KEEP} | (answer if item["n"] == 5 else {}) for item in items]
    with pytest.raises(ValueError, match="item 5:"):
        record_second_review(items, answers, "second-model")


def test_second_review_with_a_missing_answer_is_refused():
    _, rows, categories = passed(40)
    items = second_review_items(rows, categories)
    with pytest.raises(ValueError, match="item 50"):
        record_second_review(items, [{"n": item["n"], **KEEP} for item in items[:-1]], "second-model")


def test_second_review_with_a_repeated_or_unknown_item_number_is_refused():
    _, rows, categories = passed(40)
    items = second_review_items(rows, categories)
    answers = [{"n": item["n"], **KEEP} for item in items]
    for extra in ({"n": 5, **KEEP}, {"n": 51, **KEEP}):
        with pytest.raises(ValueError, match="item number"):
            record_second_review(items, answers + [extra], "second-model")


def test_second_review_commands_print_a_sheet_and_write_the_record(tmp_path, capsys):
    candidates, rows, categories = passed(40)
    for name, content in (("candidates", candidates), ("review", rows)):
        (tmp_path / name).write_text("".join(json.dumps(row) + "\n" for row in content))
    (tmp_path / "categories").write_text(json.dumps(categories))
    paths = ["--review", str(tmp_path / "review"), "--categories", str(tmp_path / "categories")]

    main(["second-review-sheet", *paths, "--candidates", str(tmp_path / "candidates"),
          "--corpus", str(FIXTURES / "corpus"), "--sheet", "7"])
    sheet = capsys.readouterr().out
    assert sheet.startswith("# Review sheet") and "## Item 50\n" in sheet and "## Item 1\n" not in sheet

    (tmp_path / "answers").write_text("".join(
        json.dumps({"n": n, **KEEP} | ({"standalone": "fragment", "verdict": "reject", "reason": "fragment"} if n < 30 else {}))
        + "\n" for n in range(1, 51)
    ))
    main(["record-second-review", *paths, "--answers", str(tmp_path / "answers"), "--reviewer", "second-model",
          "--out", str(tmp_path / "review2")])
    assert len(read_jsonl(tmp_path / "review2")) == 50
    assert "wrote 50 review rows" in capsys.readouterr().out

    third = ["--third", "--second-review", str(tmp_path / "review2")]
    main(["second-review-sheet", *paths, *third, "--candidates", str(tmp_path / "candidates"),
          "--corpus", str(FIXTURES / "corpus"), "--sheet", "1"])
    assert "complete sentence or sentences" in capsys.readouterr().out

    count = len(third_review_items(rows, read_jsonl(tmp_path / "review2"), categories))
    (tmp_path / "answers3").write_text("".join(
        json.dumps({"n": n, "answered": "yes", "leak": "no", "justification": "Answers it.", "verdict": "keep"}) + "\n"
        for n in range(1, count + 1)
    ))
    main(["record-second-review", *paths, *third, "--answers", str(tmp_path / "answers3"), "--reviewer", "third-model",
          "--out", str(tmp_path / "review3")])
    assert all("answered" in row and "standalone" not in row for row in read_jsonl(tmp_path / "review3"))
    assert len(read_jsonl(tmp_path / "review3")) == count


def test_third_review_with_too_few_fragments_for_its_decoys_is_refused():
    _, rows, categories = passed(40)
    second = second_review(rows, categories, fragments={"q-1", "q-2"})
    with pytest.raises(ValueError, match="too few fragments"):
        third_review_items(rows, second, categories)


def test_items_the_second_review_rejects_leave_the_golden_set_and_the_rest_keep_everything_but_the_version():
    candidates, rows, categories = passed(MIN_ITEMS + 10)
    v1 = build_golden_set(candidates, rows, categories)

    unchanged = build_golden_set(candidates, rows, categories, second_review(rows, categories))
    assert unchanged == [item | {"second_review": "kept", "second_reviewer": "second-model"} for item in v1]

    v2 = build_golden_set(candidates, rows, categories, second_review(rows, categories, rejected={"q-3", "q-8"}))
    assert v2 == [
        item | {"version": 2, "second_review": "kept", "second_reviewer": "second-model"} for item in v1 if item["id"] not in ("q-3", "q-8")
    ]


def test_below_the_minimum_the_golden_set_is_topped_up_from_unused_items_the_second_review_kept():
    candidates, rows, categories = passed(MAX_ITEMS + 10)
    unused = sorted(row["id"] for row in rows if row.get("used") is False)
    categories["items"] |= {id: "rule" for id in unused}
    v1 = build_golden_set(candidates, rows, categories)
    lost = {item["id"] for item in v1[:MAX_ITEMS - MIN_ITEMS + 4]}  # 4 below the minimum

    record = second_review(rows, categories, rejected=lost | {unused[0]})
    v2 = build_golden_set(candidates, rows, categories, record)

    assert v2 == build_golden_set(candidates, rows, categories, record)
    assert len(v2) == MIN_ITEMS and {item["version"] for item in v2} == {2}
    added = [item for item in v2 if item["id"] in unused]
    assert len(added) == 4 and unused[0] not in {item["id"] for item in added}
    assert [item for item in v2 if item["id"] not in unused] == [
        item | {"version": 2, "second_review": "kept", "second_reviewer": "second-model"} for item in v1 if item["id"] not in lost
    ]
    rule = Counter(item["split"] for item in v2 if item["category"] == "rule")
    assert abs(rule["tuning"] - 0.6 * sum(rule.values())) <= 1

    # With too few spare items, every one of them is used and the set stays short.
    short = build_golden_set(candidates, rows, categories, second_review(rows, categories, rejected=lost | set(unused[:8])))
    assert len(short) == MIN_ITEMS - 4 + 2

    # The corpus is fixed: an unused item whose cited opinion is not in it cannot be added.
    for row in candidates:
        if f"q-{row['citing_opinion']}" in unused[1:4]:
            row["cited_opinion"] = "marlow-v-quill"
    fixed = build_golden_set(candidates, rows, categories, record, manifest={"state-v-pemberton": {}})
    assert len(fixed) == MIN_ITEMS and not {item["id"] for item in fixed} & set(unused[:4])


def test_golden_set_needs_a_second_review_verdict_on_every_passed_item():
    candidates, rows, categories = passed(40)
    record = [row for row in second_review(rows, categories) if row["id"] != "q-7"]
    with pytest.raises(ValueError, match="q-7"):
        build_golden_set(candidates, rows, categories, record)


def test_item_in_a_category_that_has_no_definition_is_refused():
    rows = review([{"decision": "accepted"}])
    for categories in ({"definitions": {}, "items": {"q-1": "rule"}}, {"definitions": {"rule": "A rule."}, "items": {}}):
        with pytest.raises(ValueError, match="q-1"):
            build_golden_set([candidate("1")], rows, categories)


def test_word_overlap_is_the_share_of_query_terms_found_in_the_gold_span():
    report = word_overlap(load_golden_set(FIXTURES / "golden_set.jsonl"), CORPUS)
    # "unlawfully obtained proof relied court" against "Evidence gathered in breach ... used at trial": nothing shared.
    assert report["overlap"]["tainted-evidence"] == 0.0
    # "did" is not a stopword to keyword search; the other seven terms of "did officers need warrant search
    # hot air balloon" are in the gold span, after stemming.
    assert report["overlap"]["balloon-warrant"] == 7 / 8
    # Of "quill liable lost profits lighthouse lamps", only "liable" and "profits" are in the gold span.
    assert report["overlap"]["late-delivery-damages"] == pytest.approx(2 / 6)
    assert report["low"] == ["tainted-evidence", "late-delivery-damages"]
    assert report["high"] == ["deposit-deadline", "balloon-warrant"]
    assert report["overlap"]["late-delivery-damages"] <= report["median"] <= report["overlap"]["deposit-deadline"]


def mined(citing_opinion, cited_opinion=None):
    return {"citing_opinion": citing_opinion} | ({"cited_opinion": cited_opinion} if cited_opinion else {})


def test_corpus_is_the_cited_opinions_plus_distractors_and_never_a_citing_opinion():
    golden_set = [{"citing_opinion": "c1", "gold_spans": [{"opinion_id": "gold", "start": 0, "end": 5}]}]
    stored = {id: {"path": f"/us/1/{id}", "sha256": id} for id in ["gold", "c2", "c1", "d1", "d2", "d3", "never-cited"]}
    candidates = [
        mined("c1", "gold"), mined("c2", "d1"), mined("c2", "d2"), mined("c3", "d3"),
        mined("c3", "c2"),  # a citing opinion that another one quotes
        mined("c3"),  # not located
    ]
    manifest = corpus_manifest(golden_set, stored, candidates, size=3)
    assert len(manifest) == 3 and "gold" in manifest
    assert set(manifest) < {"gold", "d1", "d2", "d3"}
    assert manifest["gold"] == stored["gold"]
    assert manifest == corpus_manifest(golden_set, stored, candidates, size=3)


def test_golden_item_whose_cited_opinion_is_a_citing_opinion_is_refused():
    golden_set = [
        {"citing_opinion": "c1", "gold_spans": [{"opinion_id": "gold", "start": 0, "end": 5}]},
        {"citing_opinion": "gold", "gold_spans": [{"opinion_id": "d1", "start": 0, "end": 5}]},
    ]
    with pytest.raises(ValueError, match="gold"):
        corpus_manifest(golden_set, {}, [], size=2)
    with pytest.raises(ValueError, match="d1"):  # the citing opinion of a candidate that is not a golden item
        corpus_manifest(golden_set[:1] + [{"citing_opinion": "c2", "gold_spans": golden_set[1]["gold_spans"]}],
                        {}, [mined("d1", "d2")], size=2)


def test_corpus_can_be_loaded_from_only_the_opinions_a_manifest_lists(tmp_path):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"state-v-pemberton": {}, "marlow-v-quill": {}}))
    assert sorted(load_corpus(FIXTURES / "corpus", manifest)) == ["marlow-v-quill", "state-v-pemberton"]

    # deposit-deadline's gold spans are in opinions the manifest leaves out.
    with pytest.raises(ValueError, match="deposit-deadline"):
        main(["evaluate", "--corpus", str(FIXTURES / "corpus"), "--manifest", str(manifest),
              "--golden-set", str(FIXTURES / "golden_set.jsonl")])


def test_manifest_hash_identifies_the_manifest_file(tmp_path):
    (tmp_path / "empty.json").write_bytes(b"{}")
    (tmp_path / "other.json").write_bytes(b"{} ")
    # The published sha256 of the two bytes "{}".
    assert manifest_hash(tmp_path / "empty.json") == "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"
    assert manifest_hash(tmp_path / "other.json") != manifest_hash(tmp_path / "empty.json")


# The committed golden set and corpus manifest.

GOLDEN_SET = load_golden_set(ROOT / "golden/golden_set.jsonl")


def test_committed_golden_set_is_what_both_review_records_and_the_seed_give():
    candidates = read_jsonl(ROOT / "golden/candidates.jsonl")
    review = read_jsonl(ROOT / "golden/review.jsonl")
    categories = json.loads((ROOT / "golden/categories.json").read_text())
    second = read_jsonl(ROOT / "golden/review2.jsonl")
    manifest = json.loads((ROOT / "golden/corpus_manifest.json").read_text())
    third = read_jsonl(ROOT / "golden/review3.jsonl")
    holes = read_jsonl(ROOT / "golden/hole_review.jsonl")
    confirmation = read_jsonl(ROOT / "golden/hole_confirmation.jsonl")
    assert build_golden_set(candidates, review, categories, second, manifest, third, holes, confirmation) == GOLDEN_SET
    assert {item["split"] for item in GOLDEN_SET} == {"tuning", "held-out"}

    # Against v1: nothing the second review rejected is in, and what stayed kept its query, category and split.
    v1 = {item["id"]: item for item in build_golden_set(candidates, review, categories)}
    third_kept = {row["id"] for row in third if row["verdict"] == "keep"}
    rejected = {row["id"] for row in second if row["verdict"] == "reject"} - third_kept
    ids = {item["id"] for item in GOLDEN_SET}
    assert not ids & rejected
    assert set(v1) - rejected <= ids
    for item in GOLDEN_SET:
        if item["id"] in v1:
            assert [item[key] for key in ("query", "category", "split")] == [
                v1[item["id"]][key] for key in ("query", "category", "split")
            ]
    assert ids != set(v1) and {item["version"] for item in GOLDEN_SET} == {3}


def test_committed_second_review_record_covers_every_passed_item_and_the_decoys():
    review = read_jsonl(ROOT / "golden/review.jsonl")
    second = read_jsonl(ROOT / "golden/review2.jsonl")
    assert sorted(row["id"] for row in second if not row["decoy"]) == sorted(row["id"] for row in review if "query" in row)
    assert sum(row["decoy"] for row in second) == DECOYS
    assert {row["reviewer"] for row in second}.isdisjoint({row["drafter"] for row in review})

    third = read_jsonl(ROOT / "golden/review3.jsonl")
    assert sorted(row["id"] for row in third if not row["decoy"]) == sorted(
        row["id"] for row in second if row.get("reason") == "fragment"
    )
    assert sum(row["decoy"] for row in third) == THIRD_DECOYS
    assert {row["reviewer"] for row in third}.isdisjoint({row["drafter"] for row in review})


def test_committed_corpus_manifest_has_every_cited_opinion_and_no_citing_opinion():
    manifest = json.loads((ROOT / "golden/corpus_manifest.json").read_text())
    assert len(manifest) == 1000
    assert {span["opinion_id"] for item in GOLDEN_SET for span in item["gold_spans"]} <= set(manifest)
    assert not {item["citing_opinion"] for item in GOLDEN_SET} & set(manifest)


def test_spot_check_sheet_has_20_golden_items_and_no_unfilled_placeholder(capsys):
    main(["spot-check", "--corpus", str(FIXTURES / "corpus"),
          "--candidates", str(FIXTURES / "spot_check_candidates.jsonl"),
          "--golden-set", str(FIXTURES / "spot_check_golden_set.jsonl")])
    sheet = capsys.readouterr().out
    assert sheet.count("\n## q-") == 20
    assert "out of 20." in sheet
    assert "{" not in sheet and "}" not in sheet
    assert sheet.count("**Agree or disagree:**") == 21  # the instructions and one per golden item


@pytest.mark.data
def test_committed_corpus_manifest_is_what_the_command_writes(tmp_path):
    """Needs the mining output, which is not in git: EXHIBIT_DATA=<data> uv run pytest -m data"""
    data = os.environ.get("EXHIBIT_DATA")
    assert data, "set EXHIBIT_DATA to the data directory `exhibit fetch --volumes` and `exhibit mine` filled"

    main(["corpus-manifest", "--data-dir", data, "--out", str(tmp_path / "manifest.json")])

    assert (tmp_path / "manifest.json").read_bytes() == (ROOT / "golden/corpus_manifest.json").read_bytes()
