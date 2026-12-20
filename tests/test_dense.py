"""Dense retrieval through the evaluate operation, on the fixture corpus.

A fake embedder stands in for the model, so no test downloads one or touches
the network. At chunk size 200 the fixture corpus has 9 chunks.
"""

import re
import sys
import zlib
from pathlib import Path

import numpy as np
import pytest

from exhibit.dense import load_embedder
from exhibit.evaluate import Config, evaluate, load_corpus, load_golden_set

FIXTURES = Path(__file__).parent / "fixtures"
CORPUS = load_corpus(FIXTURES / "corpus")
GOLDEN_SET = load_golden_set(FIXTURES / "golden_set.jsonl")
DENSE = Config(chunk_size=200, retrieval="dense", embedding_model="fake")


class WordEmbedder:
    """One dimension per word (by crc32), so cosine similarity is shared wording. A token is a word."""

    query_prefix = "query: "
    document_prefix = ""
    max_tokens = 1000
    device = "none"

    def __init__(self, **settings):
        vars(self).update(settings)
        self.embedded = []  # (how many texts, prefix) per call

    def count_tokens(self, texts, prefix):
        return [len((prefix + text).split()) for text in texts]

    def embed(self, texts, prefix):
        self.embedded.append((len(texts), prefix))
        vectors = np.zeros((len(texts), 256), dtype=np.float32)
        for row, text in enumerate(texts):
            for word in re.findall(r"[a-z]+", text.lower()):
                vectors[row, zlib.crc32(word.encode()) % 256] += 1
        return vectors


class SameVectorEmbedder(WordEmbedder):
    def embed(self, texts, prefix):
        return np.ones((len(texts), 4), dtype=np.float32)


def by_id(result):
    return {query["id"]: query for query in result["queries"]}


def test_dense_config_ranks_the_chunk_that_shares_the_querys_wording_first(tmp_path):
    result = evaluate(DENSE, GOLDEN_SET, CORPUS, embedder=WordEmbedder(), cache_dir=tmp_path)

    # The query's words are all in the first chunk of State v. Pemberton,
    # which holds the whole gold span.
    hit = by_id(result)["balloon-warrant"]
    assert hit["results"][0]["chunk_id"] == "state-v-pemberton:0-200"
    assert (hit["recall@10"], hit["mrr@10"], hit["ndcg@10"]) == (1.0, 1.0, 1.0)
    # Every chunk has a similarity, so all 9 chunks come back.
    assert len(hit["results"]) == 9
    assert result["config"]["embedding_model"] == "fake"


def test_chunks_with_equal_similarity_are_ranked_by_chunk_id(tmp_path):
    result = evaluate(DENSE, GOLDEN_SET, CORPUS, embedder=SameVectorEmbedder(), cache_dir=tmp_path)

    for query in result["queries"]:
        ranked = [(chunk["opinion_id"], chunk["start"]) for chunk in query["results"]]
        assert ranked == sorted(ranked)
        assert ranked[0] == ("harbor-v-finch", 0)


def test_second_run_reuses_the_cached_embeddings_and_gives_the_same_results(tmp_path):
    first_embedder, second_embedder = WordEmbedder(), WordEmbedder()

    first = evaluate(DENSE, GOLDEN_SET, CORPUS, embedder=first_embedder, cache_dir=tmp_path)
    second = evaluate(DENSE, GOLDEN_SET, CORPUS, embedder=second_embedder, cache_dir=tmp_path)

    # The first run embeds the 9 chunks once; the second embeds only the queries.
    assert (9, "") in first_embedder.embedded
    assert second_embedder.embedded == [(1, "query: ")] * 4
    # The build time is stored with the embeddings, so the cached run reports the first run's.
    assert second["timing"]["embedding_build_seconds"] == first["timing"]["embedding_build_seconds"] > 0
    assert "build_seconds" not in first["dense"]
    del first["timing"], second["timing"]
    assert second == first
    assert len(list(tmp_path.iterdir())) == 1


def test_anything_that_changes_the_vectors_changes_the_cache_key(tmp_path):
    def key(config=DENSE, corpus=CORPUS, **settings):
        result = evaluate(config, GOLDEN_SET, corpus, embedder=WordEmbedder(**settings), cache_dir=tmp_path)
        return result["dense"]["cache_key"]

    edited_corpus = {**CORPUS, "harbor-v-finch": CORPUS["harbor-v-finch"] + " Affirmed."}
    keys = [
        key(),
        key(Config(chunk_size=100, retrieval="dense", embedding_model="fake")),
        key(Config(chunk_size=200, retrieval="dense", embedding_model="other")),
        key(Config(chunk_size=200, retrieval="dense", embedding_model="fake", chunk_overlap=0.5)),
        key(corpus=edited_corpus),
        key(query_prefix="search_query: "),
        key(document_prefix="search_document: "),
        key(max_tokens=20),
        key(device="cpu"),
    ]
    assert len(set(keys)) == len(keys)
    assert key() == keys[0]
    assert len(list(tmp_path.iterdir())) == len(keys)


def test_chunks_over_the_input_limit_are_counted_on_the_first_run_and_on_a_cached_one(tmp_path):
    # Tokens are words here. Only the first chunk of In re Tidewater Lofts (40 words)
    # and the second of Marlow v. Quill (37) have more than 35.
    for _ in range(2):
        result = evaluate(DENSE, GOLDEN_SET, CORPUS, embedder=WordEmbedder(max_tokens=35), cache_dir=tmp_path)
        assert result["dense"]["chunks"] == 9
        assert result["dense"]["over_limit"] == 2
        assert result["dense"]["max_tokens"] == 35

    roomy = evaluate(DENSE, GOLDEN_SET, CORPUS, embedder=WordEmbedder(), cache_dir=tmp_path)
    assert roomy["dense"]["over_limit"] == 0


def test_keyword_config_output_does_not_mention_an_embedding_model():
    result = evaluate(Config(chunk_size=200, retrieval="keyword"), GOLDEN_SET, CORPUS)
    assert result["config"] == {"chunk_size": 200, "retrieval": "keyword", "chunk_overlap": 0.15}
    assert "dense" not in result


def test_loading_a_model_without_sentence_transformers_says_how_to_install_it(monkeypatch):
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)  # makes the import fail
    with pytest.raises(RuntimeError, match="uv sync --extra dense"):
        load_embedder("BAAI/bge-small-en-v1.5")


def test_loading_an_unknown_model_names_the_known_ones():
    with pytest.raises(ValueError, match="bge-small-en-v1.5"):
        load_embedder("no-such-model")
