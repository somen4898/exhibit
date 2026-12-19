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
    assert result["aggregates"]["ndcg@10"] == pytest.approx(0.5610, abs=1e-4)


def test_every_returned_chunk_is_the_stored_text_at_its_offsets():
    result = evaluate(KEYWORD, GOLDEN_SET, CORPUS)
    returned = [chunk for query in result["queries"] for chunk in query["results"]]
    assert returned
    for chunk in returned:
        stored = CORPUS[chunk["opinion_id"]]
        assert chunk["text"] == stored[chunk["start"] : chunk["end"]]
        assert chunk["chunk_id"] == f"{chunk['opinion_id']}:{chunk['start']}-{chunk['end']}"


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
    # One relevant chunk, at rank 2: 1 / log2(3).
    assert query["ndcg@10"] == pytest.approx(0.6309, abs=1e-4)


def test_two_gold_spans_are_alternatives_and_one_is_enough():
    # The query's words are in Harbor Lettings v. Finch. In re Tidewater Lofts
    # states the same rule with none of them, so it is never returned.
    query = by_id(evaluate(KEYWORD, GOLDEN_SET, CORPUS))["deposit-deadline"]

    assert [(r["chunk_id"], r["relevant"]) for r in query["results"]] == [
        ("harbor-v-finch:0-200", True)
    ]
    assert query["recall@10"] == 1.0
    assert query["mrr@10"] == 1.0
    # nDCG counts every relevant chunk: one of two found, 1 / (1 + 1 / log2(3)).
    assert query["ndcg@10"] == pytest.approx(0.6131, abs=1e-4)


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
