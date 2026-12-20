"""The golden set operations, on the fixture corpus, and the committed golden set and corpus manifest."""

import json
from collections import Counter
from pathlib import Path

import pytest

from exhibit.__main__ import main
from exhibit.evaluate import load_corpus, load_golden_set, manifest_hash
from exhibit.golden import (
    MAX_ITEMS, build_golden_set, corpus_manifest, read_jsonl, record_review, render_sheet, word_overlap,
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


def test_committed_golden_set_is_what_the_review_record_and_the_seed_give():
    rebuilt = build_golden_set(
        read_jsonl(ROOT / "golden/candidates.jsonl"), read_jsonl(ROOT / "golden/review.jsonl"),
        json.loads((ROOT / "golden/categories.json").read_text()),
    )
    assert rebuilt == GOLDEN_SET
    assert 100 <= len(GOLDEN_SET) <= MAX_ITEMS
    assert {item["split"] for item in GOLDEN_SET} == {"tuning", "held-out"}
    assert {item["version"] for item in GOLDEN_SET} == {1}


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
