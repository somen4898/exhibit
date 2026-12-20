import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from exhibit.gate import compare, evaluate_gate_config

ROOT = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures"


def record(ranks, version=1, manifest="abc"):
    """A hand-made baseline: one query per rank, None for a query with no relevant chunk in the top 10."""
    return {
        "golden_set_version": version,
        "corpus_manifest_hash": manifest,
        "queries": [{"id": f"q{i}", "category": "rule", "rank": rank} for i, rank in enumerate(ranks)],
    }


def test_a_drop_of_exactly_one_point_passes():
    baseline = record([1] * 50 + [None] * 50)
    current = record([1] * 49 + [None] * 51)

    assert compare(baseline, current)["passed"]


def test_a_drop_of_more_than_one_point_fails():
    baseline = record([1] * 50 + [None] * 50)
    current = record([1] * 48 + [None] * 52)

    outcome = compare(baseline, current)

    assert not outcome["passed"]
    assert "0.5000 to 0.4800" in outcome["message"]


def test_rounding_error_does_not_move_the_allowed_drop():
    # 0.07 - 0.06 is 0.010000000000000009 in floating point: one point exactly, so it passes.
    assert compare(record([1] * 7 + [None] * 93), record([1] * 6 + [None] * 94))["passed"]
    # With 120 queries one lost hit is 0.0083 and two are 0.0167.
    baseline = record([1] * 32 + [None] * 88)
    assert compare(baseline, record([1] * 31 + [None] * 89))["passed"]
    assert not compare(baseline, record([1] * 30 + [None] * 90))["passed"]


def test_an_improvement_passes():
    assert compare(record([None, None]), record([1, 1]))["passed"]


def test_a_different_golden_set_version_fails_with_its_own_message():
    outcome = compare(record([1, 1], version=1), record([1, 1], version=2))

    assert not outcome["passed"]
    assert "cannot be compared" in outcome["message"]
    assert "golden set version" in outcome["message"]


def test_a_different_corpus_manifest_fails_with_its_own_message():
    outcome = compare(record([1, 1], manifest="abc"), record([1, 1], manifest="def"))

    assert not outcome["passed"]
    assert "cannot be compared" in outcome["message"]
    assert "corpus manifest" in outcome["message"]


def test_different_golden_items_under_one_version_cannot_be_compared():
    current = record([1, 1])
    current["queries"][1]["id"] = "q-new"

    outcome = compare(record([1, 1]), current)

    assert not outcome["passed"]
    assert "cannot be compared" in outcome["message"]


def test_a_golden_set_of_mixed_versions_is_refused(tmp_path):
    items = [json.loads(line) for line in (FIXTURES / "golden_set.jsonl").read_text().splitlines()]
    golden_set = tmp_path / "golden_set.jsonl"
    golden_set.write_text("".join(json.dumps({**item, "version": i % 2}) + "\n" for i, item in enumerate(items)))

    with pytest.raises(ValueError, match="more than one version"):
        evaluate_gate_config(ROOT / "golden" / "gate_config.json", golden_set, FIXTURES / "corpus", None)


def test_flipped_queries_are_listed_with_category_and_old_and_new_rank():
    baseline = record([3, None, 2, 5])
    current = record([None, 4, 7, None])
    current["queries"][0]["category"] = baseline["queries"][0]["category"] = "holding"

    outcome = compare(baseline, current)

    # q2 moved from rank 2 to rank 7 but is still a hit, so it did not flip.
    assert outcome["flipped"] == [
        {"id": "q0", "category": "holding", "old_rank": 3, "new_rank": None},
        {"id": "q1", "category": "rule", "old_rank": None, "new_rank": 4},
        {"id": "q3", "category": "rule", "old_rank": 5, "new_rank": None},
    ]
    assert not outcome["passed"]
    assert "q0  holding  rank 3 -> none" in outcome["message"]
    assert "q1  rule  rank none -> 4" in outcome["message"]


def write_baseline(tmp_path, name, hash_seed):
    # The fixture golden set predates versions, and the fixture corpus has no manifest.
    items = [json.loads(line) for line in (FIXTURES / "golden_set.jsonl").read_text().splitlines()]
    golden_set = tmp_path / "golden_set.jsonl"
    golden_set.write_text("".join(json.dumps({**item, "version": 1}) + "\n" for item in items))
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({path.stem: {} for path in (FIXTURES / "corpus").glob("*.txt")}, sort_keys=True))
    out = tmp_path / name
    subprocess.run(
        [sys.executable, "-m", "exhibit", "baseline", "--corpus", FIXTURES / "corpus", "--manifest", manifest,
         "--golden-set", golden_set, "--config", ROOT / "golden" / "gate_config.json", "--out", out],
        env={**os.environ, "PYTHONHASHSEED": hash_seed},
        check=True,
        capture_output=True,
    )
    return out.read_bytes()


def test_the_baseline_command_writes_the_same_bytes_on_every_run(tmp_path):
    first = write_baseline(tmp_path, "a.json", "1")
    baseline = json.loads(first)

    assert write_baseline(tmp_path, "b.json", "2") == first
    assert baseline["golden_set_version"] == 1
    assert len(baseline["corpus_manifest_hash"]) == 64
    assert baseline["config"] == {"chunk_size": 1000, "retrieval": "keyword", "chunk_overlap": 0.15}
    assert baseline["aggregates"]["queries"] == len(baseline["queries"])
    assert set(baseline["queries"][0]) == {"id", "category", "recall@10", "mrr@10", "ndcg@10", "rank"}
    # A baseline compared with the run that made it passes with nothing flipped.
    outcome = compare(baseline, baseline)
    assert outcome["passed"] and outcome["flipped"] == []


@pytest.mark.gate
def test_gate():
    """The gate. Needs the real corpus: EXHIBIT_CORPUS=<data>/opinions uv run pytest -m gate"""
    corpus = os.environ.get("EXHIBIT_CORPUS")
    assert corpus, "the gate needs the corpus: set EXHIBIT_CORPUS to the directory `exhibit fetch` filled (DATA/opinions)"
    golden = ROOT / "golden"
    baseline = json.loads((golden / "baseline.json").read_text())

    current = evaluate_gate_config(
        golden / "gate_config.json", golden / "golden_set.jsonl", corpus, golden / "corpus_manifest.json"
    )

    outcome = compare(baseline, current)
    print(outcome["message"])
    assert outcome["passed"], outcome["message"]
