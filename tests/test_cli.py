import json
import os
import subprocess
import sys
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"


def run_evaluate(hash_seed):
    return subprocess.run(
        [sys.executable, "-m", "exhibit", "evaluate", "--chunk-size", "200",
         "--corpus", FIXTURES / "corpus", "--golden-set", FIXTURES / "golden_set.jsonl"],
        env={**os.environ, "PYTHONHASHSEED": hash_seed},
        capture_output=True,
        check=True,
    ).stdout


def test_evaluate_prints_per_query_results_and_aggregates_identically_on_every_run():
    first = run_evaluate("1")
    lines = [line.split() for line in first.decode().splitlines()]

    assert ["late-delivery-damages", "holding", "1.0000", "0.5000", "0.6309"] in lines
    assert ["tainted-evidence", "rule", "0.0000", "0.0000", "0.0000"] in lines
    assert ["all", "4", "queries", "0.7500", "0.6250", "0.6577"] in lines
    # A separate process with different string hashing must print the same bytes.
    assert run_evaluate("2") == first


def test_evaluate_scores_only_the_split_asked_for(tmp_path):
    items = [json.loads(line) for line in (FIXTURES / "golden_set.jsonl").read_text().splitlines()]
    for item in items:
        item["split"] = "held-out" if item["id"] == "tainted-evidence" else "tuning"
    golden_set = tmp_path / "golden_set.jsonl"
    golden_set.write_text("".join(json.dumps(item) + "\n" for item in items))

    output = subprocess.run(
        [sys.executable, "-m", "exhibit", "evaluate", "--chunk-size", "200", "--split", "tuning",
         "--corpus", FIXTURES / "corpus", "--golden-set", golden_set],
        capture_output=True, check=True, text=True,
    ).stdout

    assert "tainted-evidence" not in output
    # The three tuning queries all hit, at ranks 1, 2 and 1.
    assert ["all", "3", "queries", "1.0000", "0.8333", "0.8770"] in [line.split() for line in output.splitlines()]


def test_evaluate_refuses_a_dense_config_without_an_embedding_model():
    run = subprocess.run(
        [sys.executable, "-m", "exhibit", "evaluate", "--retrieval", "dense",
         "--corpus", FIXTURES / "corpus", "--golden-set", FIXTURES / "golden_set.jsonl"],
        capture_output=True, text=True,
    )
    assert run.returncode == 2
    assert "--embedding-model" in run.stderr


def test_evaluate_refuses_a_hybrid_config_without_an_embedding_model():
    run = subprocess.run(
        [sys.executable, "-m", "exhibit", "evaluate", "--retrieval", "hybrid",
         "--corpus", FIXTURES / "corpus", "--golden-set", FIXTURES / "golden_set.jsonl"],
        capture_output=True, text=True,
    )
    assert run.returncode == 2
    assert "--embedding-model" in run.stderr
