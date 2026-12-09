
"""Traditional lexical retrieval for ReviewRadar."""

import re

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def tokenize(text):
    """Normalize English text while preserving negation words."""
    text = text.lower().replace("’", "'")
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text)


class LexicalRetriever:

    def __init__(self, documents, method="bm25"):
        self.method = method

        if method == "bm25":
            tokenized_documents = [
                tokenize(text) for text in documents
            ]

            self.index = BM25Okapi(
                tokenized_documents,
                k1=1.5,
                b=0.75
            )

        elif method == "tfidf":
            self.vectorizer = TfidfVectorizer(
                tokenizer=tokenize,
                token_pattern=None,
                lowercase=False
            )

            self.document_vectors = (
                self.vectorizer.fit_transform(documents)
            )

        else:
            raise ValueError(
                f"Unsupported retrieval method: {method}"
            )

    def score(self, query):
        """Return one relevance score per document."""

        if self.method == "bm25":
            scores = self.index.get_scores(
                tokenize(query)
            )

        else:
            query_vector = self.vectorizer.transform(
                [query]
            )

            scores = cosine_similarity(
                query_vector,
                self.document_vectors
            ).ravel()

        return np.asarray(scores, dtype=np.float32)
