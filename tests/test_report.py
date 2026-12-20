"""The paired comparison on hand-made result sets, and the ladder report on the fixture corpus."""

import re
from pathlib import Path

import numpy as np
import pytest

from exhibit.evaluate import Config, load_corpus, load_golden_set
from exhibit.report import OUTSIDE_NOISE, WITHIN_NOISE, ladder_report, paired_comparison, recall_interval
from test_dense import WordEmbedder
from test_hybrid_and_rerank import RopeReranker

FIXTURES = Path(__file__).parent / "fixtures"


def result(hits):
    """A hand-made evaluate result: query q0, q1, ... with recall@10 of 1 where `hits` has an x."""
    return {"queries": [{"id": f"q{i}", "recall@10": float(hit == "x")} for i, hit in enumerate(hits)]}


def test_a_step_that_only_gains_queries_has_an_interval_above_zero():
    before = result("xx......")
    after = result("xxxxxxxx")

    step = paired_comparison(before, after)

    assert step["gained"] == ["q2", "q3", "q4", "q5", "q6", "q7"]
    assert step["lost"] == []
    assert step["difference"] == 0.75
    # No query was lost, so no resample can fall below zero, and one with no gained query is 1 in 4 ** 8.
    low, high = step["interval"]
    assert 0 < low <= 0.75 <= high <= 1
    assert step["reading"] == OUTSIDE_NOISE

    reverse = paired_comparison(after, before)
    assert (reverse["gained"], len(reverse["lost"]), reverse["difference"]) == ([], 6, -0.75)
    assert reverse["interval"] == (-high, -low)
    assert reverse["reading"] == OUTSIDE_NOISE


def test_a_step_that_gains_as_many_queries_as_it_loses_is_within_noise():
    step = paired_comparison(result("xx......"), result("..xx...."))

    assert (step["gained"], step["lost"]) == (["q2", "q3"], ["q0", "q1"])
    assert step["difference"] == 0
    low, high = step["interval"]
    assert low < 0 < high
    assert step["reading"] == WITHIN_NOISE == "within noise: the interval includes zero"


def test_the_interval_is_the_same_on_every_run_and_moves_with_the_seed():
    before, after = result("xx...x..x..."), result("x.xxx..xx.x.")

    assert paired_comparison(before, after) == paired_comparison(before, after)
    intervals = {paired_comparison(before, after, resamples=200, seed=seed)["interval"] for seed in range(5)}
    assert len(intervals) > 1


def test_results_over_different_queries_cannot_be_paired():
    with pytest.raises(ValueError, match="same queries"):
        paired_comparison(result("x."), result("x.."))


def test_a_metric_that_is_not_hit_or_miss_cannot_be_compared():
    half = {"queries": [{"id": "a", "mrr@10": 0.5}]}
    with pytest.raises(ValueError, match="mrr@10"):
        paired_comparison(half, half, metric="mrr@10")


def test_the_comparison_can_be_made_on_recall_within_the_budget():
    before = {"queries": [{"id": "a", "recall@10": 1.0, "recall@budget": 0.0}]}
    after = {"queries": [{"id": "a", "recall@10": 1.0, "recall@budget": 1.0}]}

    assert paired_comparison(before, after)["gained"] == []
    assert paired_comparison(before, after, metric="recall@budget")["gained"] == ["a"]


LADDER = [
    ("keyword", Config(200, "keyword"), ()),
    ("null run", Config(200, "null"), ("keyword",)),
    ("dense, fake", Config(200, "dense", embedding_model="fake"), ("keyword",)),
    ("dense, fake + reranker", Config(200, "dense", embedding_model="fake", reranker="rope"), ("dense, fake", "keyword")),
]


def write_report(tmp_path, versions=(7,), ladder=LADDER, held_out=("balloon-warrant",), **options):
    golden_set = load_golden_set(FIXTURES / "golden_set.jsonl")
    for number, item in enumerate(golden_set):
        item["version"] = versions[number % len(versions)]
        item["split"] = "held-out" if item["id"] in held_out else "tuning"
    return ladder_report(ladder, golden_set, load_corpus(FIXTURES / "corpus"), "abc123",
                         load_embedder=lambda model: WordEmbedder(), load_reranker=lambda model: RopeReranker(),
                         cache_dir=tmp_path, notes=["- **Added step:** a note."], **options)


def rows(report):
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in report.splitlines() if line.startswith("|")]


def test_the_report_scores_only_the_tuning_split_and_says_so(tmp_path):
    report = write_report(tmp_path)

    assert "the tuning split, 3 of the 4 golden items of golden set v7" in report
    assert "`abc123`" in report
    assert "one query is 33.3 points" in report
    # The tuning queries: deposit-deadline hits at rank 1 (one chunk, 200 characters), late-delivery-damages
    # at rank 2 (two chunks, 400) and tainted-evidence misses (the last chunk of Marlow v. Quill, 115):
    # 715 characters over 3 queries. The held-out query is not scored.
    assert ["keyword", "200", "0.6667", "0.5000", "0.5436", "238", "0.6667"] in rows(report)
    assert ["Config", "holding (1)", "rule (2)"] in rows(report)
    assert ["keyword", "1.0000", "0.5000"] in rows(report)


def test_every_step_shows_gained_and_lost_queries_and_the_fixed_wording(tmp_path):
    report = write_report(tmp_path)

    # The null run loses both of keyword's hits. Two of three resampled queries are lost on average,
    # and a resample with no lost query is 1 in 27, so the interval reaches zero.
    null_step = [row for row in rows(report) if row[:2] == ["null run", "keyword"]]
    assert [row[2:5] for row in null_step] == [["0", "2", "-0.6667"]] * 2  # top 10, and within the budget
    assert null_step[0][6] == WITHIN_NOISE
    assert "better" not in report and "improve" not in report


def test_a_second_run_changes_nothing_above_the_timing_section(tmp_path):
    first, second = write_report(tmp_path), write_report(tmp_path)

    deterministic, timing = first.split("## Timing")
    assert second.split("## Timing")[0] == deterministic
    assert "## Timing" not in timing  # it is the last section
    # Measured times are matched by shape, never by value: a slow machine does not measure 0.0 ms.
    assert re.search(r"\| null run \| \d+\.\d ms \|  \| no index \|", timing)
    assert " s (built in this run) |" in timing
    assert re.search(r"\| dense, fake \| \d+\.\d ms \|  \| embeddings \d+ s \(recorded when they were built and cached\) \|", timing)
    assert "s per query (recorded when they were scored)" in timing


def test_embeddings_cached_before_build_times_were_stored_are_reported_as_cached(tmp_path):
    write_report(tmp_path)
    (cache,) = tmp_path.glob("*.npz")
    with np.load(cache) as cached:
        np.savez(cache, vectors=cached["vectors"], over_limit=cached["over_limit"])

    assert re.search(r"\| dense, fake \| \d+\.\d ms \|  \| embeddings cached; the build time was not recorded \|",
                     write_report(tmp_path))


def test_a_golden_set_of_mixed_versions_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="more than one version"):
        write_report(tmp_path, versions=(1, 2))


def test_a_reranked_step_reports_its_pairs_and_can_be_compared_with_two_earlier_steps(tmp_path):
    report = write_report(tmp_path)

    # 3 tuning queries, each scored with all 9 chunks; a query and a chunk are under 100 words together.
    reranker_row = [row for row in rows(report) if row[:2] == ["dense, fake + reranker", "`rope`"]]
    assert [row[2:6] for row in reranker_row] == [["27", "0", "0.0%", "100"]]
    compared_with = [row[1] for row in rows(report) if row[0] == "dense, fake + reranker" and row[-1] == WITHIN_NOISE]
    assert compared_with == ["dense, fake", "keyword"] * 2  # top 10, and within the budget
    assert "- **Added step:** a note." in report
    assert '- **Best method:** at chunk size 200 the config with the highest recall@10, ties broken by MRR@10, is "dense, fake".' in report
    assert f'Its difference in recall@10 from "keyword" is {WITHIN_NOISE}.' in report


def test_only_the_best_method_may_be_run_at_another_chunk_size(tmp_path):
    # Dense scores above keyword at chunk size 200, so keyword is not the method to run at 100.
    with pytest.raises(ValueError, match="'keyword, 100' is at chunk size 100 but is not the best method"):
        write_report(tmp_path, ladder=[*LADDER[:3], ("keyword, 100", Config(100, "keyword"), ("keyword",))])

    assert "dense, fake, 100" in write_report(
        tmp_path, ladder=[*LADDER[:3], ("dense, fake, 100", Config(100, "dense", embedding_model="fake"), ("dense, fake",))])


def test_a_configs_own_interval_is_around_its_recall_and_closes_when_every_query_agrees():
    assert recall_interval(result("xxxx")) == (1, 1)
    low, high = recall_interval(result("xx......"))
    assert 0 <= low < 0.25 < high < 1
    assert recall_interval(result("xx......")) == (low, high)


HELD_OUT = ("deposit-deadline", "late-delivery-damages")


def test_the_held_out_report_scores_only_that_split_beside_the_tuning_split_on_mined_gold_spans(tmp_path):
    report = write_report(tmp_path, held_out=HELD_OUT, split="held-out")

    assert report.startswith("# The config ladder on the held-out split\n\nWritten by `exhibit report --split held-out`.")
    assert "the held-out split, 2 of the 4 golden items of golden set v7." in report
    assert "comparable with the tuning ladder's \"mined gold spans only\" column" in report
    assert "Best method" not in report
    # Keyword hits both held-out queries, so every resample does; of the two tuning queries it hits one.
    (keyword,) = [row for row in rows(report) if row[:2] == ["keyword", "200"]]
    assert (keyword[2], keyword[-2:]) == ("1.0000", ["[1.0000, 1.0000]", "0.5000"])
    assert ["Config", "holding (1)", "rule (1)"] in rows(report)
    assert "better" not in report and "improve" not in report


def test_the_held_out_report_says_for_every_step_whether_the_two_splits_read_the_same(tmp_path):
    report = write_report(tmp_path, held_out=HELD_OUT, split="held-out", recommended="keyword")

    against = report.split("## Against the tuning split")[1].split("## Timing")[0]
    # The null run loses keyword's one tuning hit and both held-out hits: with two queries only the second
    # interval stays below zero.
    assert ["null run", "keyword", "-0.5000", "[-1.0000, +0.0000]", "-1.0000", "[-1.0000, -1.0000]",
            "different: within noise on the tuning split only"] in rows(against)
    assert "steps have the same reading on both splits" in against
    assert "- **Held-out:** keyword (1.0000), " in against
    assert 'The recommended config is "keyword".' in against
    assert "On held-out recall@10 no config is above it (1.0000)." in against
    assert 'it is not the highest' in write_report(tmp_path, held_out=HELD_OUT, split="held-out", recommended="null run")


def test_the_tuning_column_of_the_held_out_report_leaves_out_gold_spans_added_by_hole_filling(tmp_path):
    def tuning_column(golden_set_path):
        golden_set = load_golden_set(golden_set_path)
        for item in golden_set:
            item["version"], item["split"] = 3, "held-out" if item["id"] in HELD_OUT else "tuning"
            if item["id"] == "tainted-evidence":  # keyword misses it; its one result as a hole would make it a hit
                item["gold_spans"].append({"opinion_id": "marlow-v-quill", "start": 340, "end": 455, "source": "hole-filling"})
        report = ladder_report(LADDER[:2], golden_set, load_corpus(FIXTURES / "corpus"), "abc123", cache_dir=tmp_path,
                               split="held-out")
        return [row[-1] for row in rows(report) if row[:2] == ["keyword", "200"]]

    assert tuning_column(FIXTURES / "golden_set.jsonl") == ["0.5000"]


def test_a_method_that_is_not_the_best_on_the_held_out_split_does_not_stop_its_report(tmp_path):
    ladder = [*LADDER[:3], ("keyword, 100", Config(100, "keyword"), ("keyword",))]  # refused on the tuning split

    assert "| keyword, 100 | 100 |" in write_report(tmp_path, ladder=ladder, split="held-out")
