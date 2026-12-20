"""Hybrid fusion and reranking through the evaluate operation, on corpora small enough to check by hand.

A fake embedder and a fake reranker stand in for the models, so no test
downloads one or touches the network. Every opinion here is one chunk.
"""

import sys

import numpy as np
import pytest

from exhibit.evaluate import Config, evaluate
from exhibit.rerank import load_reranker

# Keyword search for "anchor" ranks by how often the word appears: a, b, c. Opinion d is not returned.
CORPUS = {
    "a": "anchor anchor anchor rope",
    "b": "anchor anchor rope rope",
    "c": "anchor rope rope rope",
    "d": "sail sail sail sail",
}
GOLDEN_SET = [
    {"id": "q", "query": "anchor", "category": "x", "gold_spans": [{"opinion_id": "a", "start": 0, "end": 25}]}
]
KEYWORD = Config(chunk_size=1000, retrieval="keyword")
HYBRID = Config(chunk_size=1000, retrieval="hybrid", embedding_model="fake")
RERANKED = Config(chunk_size=1000, retrieval="keyword", reranker="fake")


class FixedEmbedder:
    """The query is the vector (1, 0); each opinion has the vector given for it, so dense search ranks by its first number."""

    query_prefix = "query: "
    document_prefix = ""
    max_tokens = 1000
    device = "none"

    def __init__(self, vectors):
        self.vectors = vectors

    def count_tokens(self, texts, prefix):
        return [len(text.split()) for text in texts]

    def embed(self, texts, prefix):
        if prefix == self.query_prefix:
            return np.array([[1.0, 0.0]] * len(texts), dtype=np.float32)
        opinion = {text: opinion_id for opinion_id, text in CORPUS.items()}
        return np.array([self.vectors[opinion[text]] for text in texts], dtype=np.float32)


class RopeReranker:
    """Scores a chunk by how many times it says "rope". A token is a word."""

    max_tokens = 100
    device = "none"

    def __init__(self, **settings):
        vars(self).update(settings)
        self.scored = []  # how many chunks, per call

    def count_tokens(self, query, texts):
        return [len((query + " " + text).split()) for text in texts]

    def score(self, query, texts):
        self.scored.append(len(texts))
        return [float(text.split().count("rope")) for text in texts]


class SameScoreReranker(RopeReranker):
    def score(self, query, texts):
        return [0.5] * len(texts)


class NumberReranker(RopeReranker):
    def score(self, query, texts):
        return [float(text.split()[-1]) for text in texts]


def ranked(result):
    return [chunk["opinion_id"] for chunk in result["queries"][0]["results"]]


def test_hybrid_config_fuses_the_keyword_and_dense_rankings_by_reciprocal_rank(tmp_path):
    # Dense search ranks c, d, b, a.
    embedder = FixedEmbedder({"c": (1, 0), "d": (0.8, 0.6), "b": (0.6, 0.8), "a": (0, 1)})

    result = evaluate(HYBRID, GOLDEN_SET, CORPUS, embedder=embedder, cache_dir=tmp_path)

    # Each ranking gives a chunk 1 / (60 + its rank):
    #   c: keyword 3rd, dense 1st   1/63 + 1/61 = 0.03227
    #   a: keyword 1st, dense 4th   1/61 + 1/64 = 0.03202
    #   b: keyword 2nd, dense 3rd   1/62 + 1/63 = 0.03200
    #   d: dense 2nd only                  1/62 = 0.01613
    assert ranked(result) == ["c", "a", "b", "d"]
    # The gold span is in a, at rank 2.
    assert result["queries"][0]["mrr@10"] == 0.5
    assert result["config"] == {
        "chunk_size": 1000, "retrieval": "hybrid", "chunk_overlap": 0.15, "embedding_model": "fake"}


def test_chunks_with_equal_fused_scores_are_ranked_by_chunk_id(tmp_path):
    # Dense search ranks d, c, b, a, so b (keyword 2nd, dense 3rd) and
    # c (keyword 3rd, dense 2nd) both score 1/62 + 1/63.
    embedder = FixedEmbedder({"d": (1, 0), "c": (0.8, 0.6), "b": (0.6, 0.8), "a": (0, 1)})

    result = evaluate(HYBRID, GOLDEN_SET, CORPUS, embedder=embedder, cache_dir=tmp_path)

    # a: 1/61 + 1/64 = 0.03202; b and c: 0.03200; d: dense 1st only, 1/61 = 0.01639.
    assert ranked(result) == ["a", "b", "c", "d"]


def test_reranker_re_sorts_the_results_by_its_own_scores(tmp_path):
    assert ranked(evaluate(KEYWORD, GOLDEN_SET, CORPUS)) == ["a", "b", "c"]

    result = evaluate(RERANKED, GOLDEN_SET, CORPUS, reranker=RopeReranker(), cache_dir=tmp_path)

    # "rope" appears 3 times in c, twice in b, once in a.
    assert ranked(result) == ["c", "b", "a"]
    # The gold span is in a: rank 1 before reranking, rank 3 after.
    assert result["queries"][0]["mrr@10"] == 1 / 3
    assert result["config"]["reranker"] == "fake"
    assert result["rerank"]["pairs"] == 3
    assert (result["rerank"]["reordered"], result["rerank"]["hits_gained"], result["rerank"]["hits_lost"]) == (1, 0, 0)


def test_chunks_the_reranker_scores_equally_are_ranked_by_chunk_id(tmp_path):
    # Dense search ranks d, c, b, a.
    embedder = FixedEmbedder({"d": (1, 0), "c": (0.8, 0.6), "b": (0.6, 0.8), "a": (0, 1)})
    config = Config(chunk_size=1000, retrieval="dense", embedding_model="fake", reranker="fake")

    result = evaluate(config, GOLDEN_SET, CORPUS, embedder=embedder, reranker=SameScoreReranker(), cache_dir=tmp_path)

    assert ranked(result) == ["a", "b", "c", "d"]
    assert result["rerank"]["reordered"] == 1


def test_reranker_sees_the_top_50_and_the_results_are_its_top_10(tmp_path):
    # 60 opinions, o10 to o69, each saying "anchor" once and then its own
    # number, so keyword search scores them equally and ranks them by chunk id.
    # The reranker prefers the higher number.
    corpus = {f"o{number}": f"anchor {number}" for number in range(10, 70)}
    golden_set = [
        {"id": "q", "query": "anchor", "category": "x", "gold_spans": [{"opinion_id": "o69", "start": 0, "end": 9}]}
    ]
    assert ranked(evaluate(KEYWORD, golden_set, corpus)) == [f"o{number}" for number in range(10, 20)]

    result = evaluate(RERANKED, golden_set, corpus, reranker=NumberReranker(), cache_dir=tmp_path)

    # o60 to o69 are outside the top 50, so the best the reranker saw is o59.
    assert ranked(result) == [f"o{number}" for number in range(59, 49, -1)]
    assert result["rerank"]["pairs"] == 50
    assert result["queries"][0]["recall@10"] == 0.0


def test_second_run_reuses_the_cached_reranker_scores_and_gives_the_same_results(tmp_path):
    first_reranker, second_reranker = RopeReranker(), RopeReranker()

    first = evaluate(RERANKED, GOLDEN_SET, CORPUS, reranker=first_reranker, cache_dir=tmp_path)
    second = evaluate(RERANKED, GOLDEN_SET, CORPUS, reranker=second_reranker, cache_dir=tmp_path)

    assert first_reranker.scored == [3]
    assert second_reranker.scored == []
    # The scoring time is kept beside the scores, so the cached run reports the first run's.
    assert second["timing"]["rerank_seconds"] == first["timing"]["rerank_seconds"] > 0
    del first["timing"], second["timing"]
    assert second == first
    assert len(list(tmp_path.glob("*"))) - len(list(tmp_path.glob("*.seconds.json"))) == 1


def test_what_changes_a_reranker_score_changes_where_it_is_cached(tmp_path):
    def key(config=RERANKED, **settings):
        result = evaluate(config, GOLDEN_SET, CORPUS, reranker=RopeReranker(**settings), cache_dir=tmp_path)
        return result["rerank"]["cache_key"]

    keys = [
        key(),
        key(Config(chunk_size=1000, retrieval="keyword", reranker="other")),
        key(max_tokens=20),
        key(device="cpu"),
    ]
    assert len(set(keys)) == len(keys)
    assert key() == keys[0]
    assert len(list(tmp_path.glob("*"))) - len(list(tmp_path.glob("*.seconds.json"))) == len(keys)


def test_scores_cached_for_one_query_and_list_of_chunks_are_not_used_for_another(tmp_path):
    evaluate(RERANKED, GOLDEN_SET, CORPUS, reranker=RopeReranker(), cache_dir=tmp_path)

    other_query, same_query = RopeReranker(), RopeReranker()
    evaluate(RERANKED, [{**GOLDEN_SET[0], "query": "anchor rope"}], CORPUS, reranker=other_query, cache_dir=tmp_path)
    # Dense search returns d as well, and a score can depend on what is scored with it.
    dense = Config(chunk_size=1000, retrieval="dense", embedding_model="fake", reranker="fake")
    embedder = FixedEmbedder({"d": (1, 0), "c": (0.8, 0.6), "b": (0.6, 0.8), "a": (0, 1)})
    evaluate(dense, GOLDEN_SET, CORPUS, embedder=embedder, reranker=same_query, cache_dir=tmp_path)

    assert other_query.scored == [3]
    assert same_query.scored == [4]


def test_pairs_over_the_rerankers_input_limit_are_counted_on_the_first_run_and_on_a_cached_one(tmp_path):
    # Tokens are words here: the query is 1 and every chunk is 4, so each pair is 5.
    for _ in range(2):
        result = evaluate(RERANKED, GOLDEN_SET, CORPUS, reranker=RopeReranker(max_tokens=4), cache_dir=tmp_path)
        assert result["rerank"]["over_limit"] == 3
        assert result["rerank"]["max_tokens"] == 4

    roomy = evaluate(RERANKED, GOLDEN_SET, CORPUS, reranker=RopeReranker(max_tokens=5), cache_dir=tmp_path)
    assert roomy["rerank"]["over_limit"] == 0


def test_loading_a_reranker_without_sentence_transformers_says_how_to_install_it(monkeypatch):
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)  # makes the import fail
    with pytest.raises(RuntimeError, match="uv sync --extra dense"):
        load_reranker("BAAI/bge-reranker-v2-m3")


def test_loading_an_unknown_reranker_names_the_known_ones():
    with pytest.raises(ValueError, match="bge-reranker-v2-m3"):
        load_reranker("no-such-model")


def test_the_budget_of_a_reranked_config_is_filled_in_the_rerankers_order_past_its_top_10(tmp_path):
    # Twelve one-chunk opinions say "anchor"; the reranker puts the one without "rope" last, at rank 12.
    corpus = {f"opinion-{number:02}": "anchor rope" for number in range(1, 12)} | {"opinion-00": "anchor"}
    golden_set = [{**GOLDEN_SET[0], "gold_spans": [{"opinion_id": "opinion-00", "start": 0, "end": 6}]}]

    (plain,) = evaluate(KEYWORD, golden_set, corpus)["queries"]
    (reranked,) = evaluate(RERANKED, golden_set, corpus, reranker=RopeReranker(), cache_dir=tmp_path)["queries"]

    assert plain["recall@10"] == 1.0
    assert len(reranked["results"]) == 10
    assert (reranked["recall@10"], reranked["recall@budget"]) == (0.0, 1.0)  # all twelve chunks fit in 10,000 characters
