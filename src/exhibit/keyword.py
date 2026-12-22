import bm25s
import Stemmer


_stemmer = Stemmer.Stemmer("english")


def tokenize(texts):
    """The terms keyword search sees in each text: English stopwords removed, the rest stemmed."""
    return bm25s.tokenize(
        texts, stopwords="en", stemmer=_stemmer, return_ids=False, show_progress=False
    )


def keyword_search(texts):
    """Index texts with BM25 and return search(query, k) -> ranked text indexes."""
    index = bm25s.BM25(method="lucene", k1=1.5, b=0.75)
    index.index(tokenize([text[:300] for text in texts]), show_progress=False)

    def search(query, k):
        tokens = tokenize(query)[0]
        if not tokens:  # a query of stopwords only; bm25s cannot score it
            return []
        scores = index.get_scores(tokens)
        # Texts sharing no term with the query are not results. Ties go to the
        # lower index, so the ranking is the same on every run.
        matching = (scores > 0).nonzero()[0].tolist()
        return sorted(matching, key=lambda i: (-scores[i], i))[:k]

    return search
