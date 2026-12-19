"""Seam 1: the evaluate operation, on the fixture corpus in tests/fixtures.

The fixture opinions are chunked at 200 characters with 15% overlap, so chunks
start every 170 characters: 0-200, 170-370, 340-...
"""

from pathlib import Path

import pytest

from exhibit.evaluate import Config, evaluate, load_corpus, load_golden_set

FIXTURES = Path(__file__).parent / "fixtures"
CORPUS = load_corpus(FIXTURES / "corpus")
GOLDEN_SET = load_golden_set(FIXTURES / "golden_set.jsonl")
KEYWORD = Config(chunk_size=200, retrieval="keyword")


def by_id(result):
    return {query["id"]: query for query in result["queries"]}


def test_keyword_config_scores_each_query_and_the_aggregates():
    result = evaluate(KEYWORD, GOLDEN_SET, CORPUS)
    queries = by_id(result)

    # The query's words are all in the first chunk of State v. Pemberton,
    # which holds the whole gold span.
    hit = queries["balloon-warrant"]
    assert (hit["recall@10"], hit["mrr@10"], hit["ndcg@10"]) == (1.0, 1.0, 1.0)

    # The query shares no word with its gold span, but "court" appears in
    # Marlow v. Quill, so something irrelevant is returned.
    miss = queries["tainted-evidence"]
    assert miss["results"]
    assert (miss["recall@10"], miss["mrr@10"], miss["ndcg@10"]) == (0.0, 0.0, 0.0)

    # Three of four queries hit; reciprocal ranks are 1, 1/2, 1 and 0.
    assert result["aggregates"]["queries"] == 4
    assert result["aggregates"]["recall@10"] == 0.75
    assert result["aggregates"]["mrr@10"] == 0.625
    # nDCG for the same ranks: 1, 1 / log2(3), 1 and 0.
    assert result["aggregates"]["ndcg@10"] == pytest.approx(0.6577, abs=1e-4)


def test_every_returned_chunk_is_the_stored_text_at_its_offsets():
    result = evaluate(KEYWORD, GOLDEN_SET, CORPUS)
    returned = [chunk for query in result["queries"] for chunk in query["results"]]
    assert returned
    for chunk in returned:
        stored = CORPUS[chunk["opinion_id"]]
        assert chunk["text"] == stored[chunk["start"] : chunk["end"]]


def test_gold_span_split_across_two_chunks_counts_only_in_the_chunk_holding_half():
    # The gold span is characters 161-304 of Marlow v. Quill (143 characters).
    # Chunk 0-200 holds its first 39 characters, chunk 170-370 holds 134.
    # Chunk 0-200 ranks first: it has "Quill", "liable", "lighthouse" and
    # "lamps", while chunk 170-370 has only "profits".
    query = by_id(evaluate(KEYWORD, GOLDEN_SET, CORPUS))["late-delivery-damages"]

    assert [(r["chunk_id"], r["relevant"]) for r in query["results"]] == [
        ("marlow-v-quill:0-200", False),
        ("marlow-v-quill:170-370", True),
    ]
    assert query["recall@10"] == 1.0
    assert query["mrr@10"] == 0.5
    # First relevant chunk at rank 2: 1 / log2(3).
    assert query["ndcg@10"] == pytest.approx(0.6309, abs=1e-4)


def test_two_gold_spans_are_alternatives_and_one_is_enough():
    # The query's words are in Harbor Lettings v. Finch. In re Tidewater Lofts
    # states the same rule with none of them, so it is never returned.
    query = by_id(evaluate(KEYWORD, GOLDEN_SET, CORPUS))["deposit-deadline"]

    assert [(r["chunk_id"], r["relevant"]) for r in query["results"]] == [
        ("harbor-v-finch:0-200", True)
    ]
    # The alternative that was not found costs nothing.
    assert (query["recall@10"], query["mrr@10"], query["ndcg@10"]) == (1.0, 1.0, 1.0)


def test_oracle_run_scores_one():
    result = evaluate(Config(chunk_size=200, retrieval="oracle"), GOLDEN_SET, CORPUS)
    assert result["aggregates"] == {"queries": 4, "recall@10": 1.0, "mrr@10": 1.0, "ndcg@10": 1.0}
    # It is fed the gold spans themselves: both alternatives for this query.
    assert [r["chunk_id"] for r in by_id(result)["deposit-deadline"]["results"]] == [
        "harbor-v-finch:26-168",
        "in-re-tidewater-lofts:23-132",
    ]


def test_null_run_scores_zero():
    result = evaluate(Config(chunk_size=200, retrieval="null"), GOLDEN_SET, CORPUS)
    assert result["aggregates"] == {"queries": 4, "recall@10": 0.0, "mrr@10": 0.0, "ndcg@10": 0.0}


def test_gold_span_outside_its_opinion_is_rejected():
    stale = [
        {
            "id": "stale-offsets",
            "query": "Did officers need a warrant?",
            "category": "holding",
            "gold_spans": [{"opinion_id": "state-v-pemberton", "start": 300, "end": 9000}],
        }
    ]
    with pytest.raises(ValueError, match="stale-offsets"):
        evaluate(KEYWORD, stale, CORPUS)


def item(query, opinion_id, start, end, id="item"):
    spans = [{"opinion_id": opinion_id, "start": start, "end": end}]
    return {"id": id, "query": query, "category": "rule", "gold_spans": spans}


def test_chunk_holding_exactly_half_of_a_gold_span_is_relevant():
    # Chunks of 10 characters start every 8: "tort lien " is 0-10 and is the
    # only chunk containing "lien".
    corpus = {"primer": "tort lien writ bail "}
    golden_set = [
        item("lien", "primer", 6, 14, id="half"),  # 4 of its 8 characters are in 0-10
        item("lien", "primer", 6, 15, id="under-half"),  # 4 of 9
    ]
    queries = by_id(evaluate(Config(chunk_size=10, retrieval="keyword"), golden_set, corpus))

    assert [r["chunk_id"] for r in queries["half"]["results"]] == ["primer:0-10"]
    assert queries["half"]["recall@10"] == 1.0
    assert queries["under-half"]["recall@10"] == 0.0


def test_equally_scored_chunks_are_ranked_by_chunk_id():
    same = "The ferry owner owed its passengers a duty of care."
    corpus = {"zephyr-v-ames": same, "abbot-v-ames": same, "moss-v-ames": same}
    golden_set = [item("ferry duty of care", "moss-v-ames", 0, len(same))]
    (query,) = evaluate(Config(chunk_size=200, retrieval="keyword"), golden_set, corpus)["queries"]

    assert [r["opinion_id"] for r in query["results"]] == [
        "abbot-v-ames",
        "moss-v-ames",
        "zephyr-v-ames",
    ]
    assert query["mrr@10"] == 0.5


def test_query_of_stopwords_only_returns_nothing():
    golden_set = [item("Is this that?", "state-v-pemberton", 20, 160)]
    (query,) = evaluate(KEYWORD, golden_set, CORPUS)["queries"]
    assert query["results"] == []
    assert query["recall@10"] == 0.0


def test_offsets_count_carriage_returns_in_the_stored_text(tmp_path):
    (tmp_path / "two-lines.txt").write_bytes(b"First line.\r\nSecond line.")
    corpus = load_corpus(tmp_path)
    golden_set = [item("second", "two-lines", 13, 25)]
    (query,) = evaluate(Config(chunk_size=200, retrieval="oracle"), golden_set, corpus)["queries"]
    assert query["results"][0]["text"] == "Second line."


@pytest.mark.parametrize(
    "config, golden_set",
    [
        (Config(chunk_size=200, retrieval="telepathy"), GOLDEN_SET),
        (Config(chunk_size=0, retrieval="keyword"), GOLDEN_SET),
        (KEYWORD, []),
    ],
)
def test_unusable_config_or_golden_set_is_rejected(config, golden_set):
    with pytest.raises(ValueError):
        evaluate(config, golden_set, CORPUS)
