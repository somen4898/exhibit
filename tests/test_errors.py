"""The error analysis, on a corpus small enough to check by hand, and the committed label record.

A fake embedder and a fake reranker stand in for the models: each gives a chunk the score written for its
text, and 0 to any other chunk. Every query gets the same ranking, so a golden item's fate depends only on
where its gold span is.
"""

from pathlib import Path

import numpy as np
import pytest

from exhibit.errors import (
    CAUSES, GOLDEN_SET_ERROR, RANKING, SPLIT, VOCABULARY, WRONG_OPINION, WRONG_PASSAGE, diagnose, error_analysis,
    record_labels, render_listing, rule_label,
)
from exhibit.evaluate import Config, evaluate
from exhibit.golden import read_jsonl

ROOT = Path(__file__).parent.parent
CONFIG = Config(chunk_size=20, retrieval="dense", embedding_model="fake", reranker="fake")

# 60 one-chunk filler opinions; dense search and the reranker both rank f59 first and f00 last among them.
CORPUS = {f"f{i:02d}": f"filler {i:02d}" for i in range(60)}
DENSE = {text: 0.5 + i / 1000 for i, text in enumerate(CORPUS.values())}
RERANK = dict(DENSE)
# First in dense search, last of the 50 for the reranker.
CORPUS["g-rank"] = "ranked gold"
DENSE["ranked gold"], RERANK["ranked gold"] = 0.99, -1.0
# Two chunks, 0 to 20 and 17 to 37: the first is at the top of both rankings, the second at the bottom of dense search.
CORPUS["two"] = "first part of two xx" + "second part here."
DENSE[CORPUS["two"][:20]] = RERANK[CORPUS["two"][:20]] = 0.98
# Six chunks of 20 characters or fewer, all at the bottom of dense search.
CORPUS["long"] = "x" * 100


def item(id, query, *spans):
    return {"id": id, "version": 3, "query": query, "category": "x", "split": "tuning",
            "gold_spans": [dict(zip(("opinion_id", "start", "end", "source"), span)) for span in spans]}


GOLDEN_SET = [
    item("hit", "filler", ("f59", 0, 9)),
    item("ranking", "ranked", ("g-rank", 0, 11)),
    item("wrong-opinion", "filler", ("f00", 0, 9)),
    item("vocabulary", "anchor", ("f01", 0, 9)),
    item("wrong-passage", "anchor", ("two", 25, 37)),
    item("split", "anchor", ("long", 10, 70)),  # no chunk of 20 characters holds 30 of these 60
    item("hole-hit", "filler", ("f00", 0, 9, "mined"), ("f59", 0, 9, "hole-filling")),
]
FAILURES = ["ranking", "wrong-opinion", "vocabulary", "wrong-passage", "split"]


class ScoreEmbedder:
    query_prefix = "query: "
    document_prefix = ""
    max_tokens = 1000
    device = "none"

    def count_tokens(self, texts, prefix):
        return [1] * len(texts)

    def embed(self, texts, prefix):
        if prefix == self.query_prefix:
            return np.array([[1.0, 0.0]] * len(texts), dtype=np.float32)
        return np.array([[s, (1 - s * s) ** 0.5] for s in (DENSE.get(text, 0.0) for text in texts)], dtype=np.float32)


class ScoreReranker:
    max_tokens = 100
    device = "none"

    def count_tokens(self, query, texts):
        return [1] * len(texts)

    def score(self, query, texts):
        return [RERANK.get(text, 0.0) for text in texts]


@pytest.fixture(scope="module")
def rows(tmp_path_factory):
    return diagnose(CONFIG, GOLDEN_SET, CORPUS, ScoreEmbedder(), tmp_path_factory.mktemp("index"), ScoreReranker())


def facts(rows, id):
    row = next(row for row in rows if row["id"] == id)
    return {key: row[key] for key in ("hit", "dense_rank", "rerank_rank", "gold_opinion_in_top", "unreachable_spans")}


def test_diagnose_says_where_the_relevant_chunk_ranked_before_and_after_the_reranker(rows):
    assert [row["id"] for row in rows if not row["hit"]] == FAILURES
    assert facts(rows, "hit") == {"hit": True, "dense_rank": 3, "rerank_rank": 2, "gold_opinion_in_top": True,
                                  "unreachable_spans": 0}
    # In the reranker's 50, and left at the bottom of them.
    assert facts(rows, "ranking") == {"hit": False, "dense_rank": 1, "rerank_rank": 50, "gold_opinion_in_top": False,
                                      "unreachable_spans": 0}
    # Deeper than the 50: 2 chunks and 60 fillers are ahead of f00, and the reranker never saw it.
    assert facts(rows, "wrong-opinion") == {"hit": False, "dense_rank": 62, "rerank_rank": None,
                                            "gold_opinion_in_top": False, "unreachable_spans": 0}
    # The first chunk of the opinion is in the top 10; the chunk with the gold span is last of all 69.
    assert facts(rows, "wrong-passage") == {"hit": False, "dense_rank": 69, "rerank_rank": None,
                                            "gold_opinion_in_top": True, "unreachable_spans": 0}
    assert facts(rows, "split") == {"hit": False, "dense_rank": None, "rerank_rank": None,
                                    "gold_opinion_in_top": False, "unreachable_spans": 1}


def test_diagnose_scores_mined_gold_spans_on_their_own(rows):
    row = next(row for row in rows if row["id"] == "hole-hit")
    assert row["hit"] and row["gold_spans"] == 2
    assert row["mined"] == {"hit": False, "dense_rank": 62, "rerank_rank": None}
    # Word overlap is the golden set's definition: against the mined span only.
    assert row["overlap"] == 1.0
    assert next(row for row in rows if row["id"] == "vocabulary")["overlap"] == 0.0


def test_diagnose_has_the_top_10_that_evaluate_scores(rows, tmp_path):
    result = evaluate(CONFIG, GOLDEN_SET, CORPUS, ScoreEmbedder(), tmp_path, ScoreReranker())
    for row, query in zip(rows, result["queries"]):
        assert row["hit"] == bool(query["recall@10"])
        assert [(r["opinion_id"], r["start"], r["end"], r["relevant"]) for r in row["results"]] == [
            (r["opinion_id"], r["start"], r["end"], r["relevant"]) for r in query["results"]]


def test_the_rule_labels_each_failure_from_its_facts(rows):
    assert {row["id"]: rule_label(row) for row in rows if not row["hit"]} == {
        "ranking": RANKING, "wrong-opinion": WRONG_OPINION, "vocabulary": VOCABULARY,
        "wrong-passage": WRONG_PASSAGE, "split": SPLIT,
    }


def test_the_rule_takes_the_first_cause_that_applies():
    # Every fact at once: each cause in turn wins once the ones before it are taken away.
    row = {"gold_spans": 2, "unreachable_spans": 2, "rerank_rank": 14, "gold_opinion_in_top": True, "overlap": 0.0}
    assert rule_label(row) == SPLIT
    row["unreachable_spans"] = 1  # one gold span can still be found
    assert rule_label(row) == RANKING
    row["rerank_rank"] = None
    assert rule_label(row) == WRONG_PASSAGE
    row["gold_opinion_in_top"] = False
    assert rule_label(row) == VOCABULARY
    row["overlap"] = 0.25
    assert rule_label(row) == WRONG_OPINION
    # The order the causes are defined in is the order of precedence; the judged cause is first.
    assert list(CAUSES) == [GOLDEN_SET_ERROR, SPLIT, RANKING, WRONG_PASSAGE, VOCABULARY, WRONG_OPINION]


def test_the_listing_shows_a_failure_with_its_gold_span_its_facts_and_what_was_retrieved(rows):
    listing = render_listing(rows, GOLDEN_SET, CORPUS)

    assert "## hit" not in listing and "## hole-hit" not in listing
    section = listing.split("## wrong-passage")[1].split("\n## ")[0]
    assert "**Query:** anchor" in section
    assert "first part of two xxsecon[[d part here.]]" in section  # the gold span in context
    assert "rank 69 of the top 1,000" in section and "not among the 50" in section
    assert "### Retrieved, rank 1: opinion two, characters 0 to 20; this opinion holds a gold span" in section
    assert section.count("### Retrieved, rank") == 10
    for cause, definition in CAUSES.items():
        assert cause in listing and definition in listing
    assert "computed label" not in listing.lower()  # the reviewer gets the facts, not a label


def answers(**labels):
    return [{"id": id, "label": label, "justification": f"because {id}"} for id, label in labels.items()]


FIRST = answers(**{"ranking": RANKING, "wrong-opinion": WRONG_OPINION, "vocabulary": VOCABULARY,
                   "wrong-passage": WRONG_PASSAGE, "split": SPLIT})
REVIEW = answers(**{"ranking": RANKING, "wrong-opinion": GOLDEN_SET_ERROR, "vocabulary": VOCABULARY,
                    "wrong-passage": WRONG_PASSAGE, "split": SPLIT})
REVIEW[1]["answered_by"] = [2]


def test_the_record_keeps_both_labels_and_the_reviewers_stands():
    record = record_labels(FIRST, REVIEW, "first-model", "reviewer-model")

    assert [row["id"] for row in record] == sorted(FAILURES)
    row = next(row for row in record if row["id"] == "wrong-opinion")
    assert row == {"id": "wrong-opinion", "first_label": WRONG_OPINION, "first_justification": "because wrong-opinion",
                   "first_reviewer": "first-model", "label": GOLDEN_SET_ERROR, "justification": "because wrong-opinion",
                   "reviewer": "reviewer-model", "agree": False, "answered_by": [2]}
    assert sum(row["agree"] for row in record) == 4


@pytest.mark.parametrize("first, review, message", [
    (FIRST, REVIEW[:-1], "different failures"),
    (FIRST + FIRST[:1], REVIEW, "twice"),
    (FIRST, [*REVIEW[:-1], {**REVIEW[-1], "label": "bad luck"}], "one of"),
    (FIRST, [*REVIEW[:-1], {**REVIEW[-1], "label": [SPLIT, RANKING]}], "one of"),
    ([*FIRST[:-1], {**FIRST[-1], "justification": ""}], REVIEW, "justification"),
])
def test_the_record_refuses_a_pass_that_does_not_give_every_failure_one_known_label(first, review, message):
    with pytest.raises(ValueError, match=message):
        record_labels(first, review, "first-model", "reviewer-model")


def test_the_analysis_counts_every_cause_and_lists_every_failure(rows):
    record = record_labels(FIRST, REVIEW, "first-model", "reviewer-model")

    analysis = error_analysis(CONFIG, rows, record, GOLDEN_SET, CORPUS, notes="A recorded note.")

    assert "5 of the 7 tuning-split queries" in analysis
    counts = analysis.split("## Counts per cause")[1].split("\n## ")[0]
    for cause, count in ((GOLDEN_SET_ERROR, 1), (SPLIT, 1), (RANKING, 1), (WRONG_PASSAGE, 1), (VOCABULARY, 1), (WRONG_OPINION, 0)):
        assert f"| {cause} | {count} |" in counts
    assert "agreed on 4 of 5" in analysis and "reviewer-model" in analysis
    table = analysis.split("## Every failure")[1].split("\n## ")[0]
    assert [line.split(" | ")[0].strip("| ") for line in table.splitlines() if line.startswith("| ") and "---" not in line][1:] \
        == FAILURES
    # The reviewer's label stands; the first label and the rule's are shown beside it.
    assert f"| wrong-opinion | x | {GOLDEN_SET_ERROR} | {WRONG_OPINION} | {WRONG_OPINION} |" in table
    # Five failures are written up, each with its query, gold span, what ranked instead and the cause.
    written = analysis.split("## Five failures")[1].split("\n## ")[0]
    assert written.count("\n### ") == 5
    assert written.count("**Query:**") == written.count("**Gold span") == written.count("**What ranked instead:**") \
        == written.count("**Cause:**") == 5
    # hole-hit is a hit only through a span added by hole filling.
    mined = analysis.split("## Failures on mined gold spans only")[1].split("\n## ")[0]
    assert "6 of 7" in mined and "| hole-hit |" in mined and "| hit |" not in mined
    assert "A recorded note." in analysis
    assert "human" not in analysis.lower()


def test_the_analysis_refuses_a_record_that_does_not_label_every_failure_exactly_once(rows):
    record = record_labels(FIRST, REVIEW, "first-model", "reviewer-model")
    with pytest.raises(ValueError, match="no label: split"):
        error_analysis(CONFIG, rows, [row for row in record if row["id"] != "split"], GOLDEN_SET, CORPUS)
    with pytest.raises(ValueError, match="more than one label: split"):
        error_analysis(CONFIG, rows, [*record, record[1]], GOLDEN_SET, CORPUS)
    with pytest.raises(ValueError, match="one of"):
        error_analysis(CONFIG, rows, [{**record[0], "label": [SPLIT, RANKING]}, *record[1:]], GOLDEN_SET, CORPUS)
    with pytest.raises(ValueError, match="not a failure: hit"):
        error_analysis(CONFIG, rows, [*record, {**record[0], "id": "hit"}], GOLDEN_SET, CORPUS)


def test_the_committed_record_gives_each_failure_one_known_label_and_the_analysis_lists_it():
    record = read_jsonl(ROOT / "golden" / "error_labels.jsonl")
    analysis = (ROOT / "docs" / "results" / "error-analysis.md").read_text(encoding="utf-8")

    ids = [row["id"] for row in record]
    assert len(set(ids)) == len(ids)
    for row in record:
        assert row["label"] in CAUSES and row["first_label"] in CAUSES
        assert row["reviewer"] != row["first_reviewer"]
        line = next(line for line in analysis.splitlines() if line.startswith(f"| {row['id']} | "))
        assert f" | {row['label']} | {row['first_label']} | " in line  # the analysis was written from this record
