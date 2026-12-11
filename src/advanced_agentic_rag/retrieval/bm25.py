import re
from collections.abc import Sequence
        
from rank_bm25 import BM25Okapi

from advanced_agentic_rag.core.models import Document, SearchResult


class BM25Retriever:
    """Keyword-based document retriever using Okapi BM25."""

    def __init__(self, documents: Sequence[Document]):
        self.documents = list(documents)

        document_ids = [doc.id for doc in self.documents]

        if len(document_ids) != len(set(document_ids)):
            raise ValueError("Document IDs must be unique")

        self.tokenized_corpus = [
            self._tokenize(doc.content)
            for doc in self.documents
        ]

        self.bm25 = (
            BM25Okapi(self.tokenized_corpus)
            if self.documents
            and all(self.tokenized_corpus)
            else None
        )

    @staticmethod
    def _tokenize(text: str) -> list:
        """Normalize text into lowercase word tokens."""
        return re.findall(r"\w+", text.lower())

    def search(
        self,
        query: str,
        top_k: int = 5,
    ) -> list:
    
        if top_k <= 0:
            raise ValueError("top_k must be positive")

        if self.bm25 is None:
            return []

        tokens = self._tokenize(query)

        if not tokens:
            return []

        scores = self.bm25.get_scores(tokens)

        ranked_indices = sorted(
            range(len(self.documents)),
            key=lambda i: (-float(scores[i]), self.documents[i].id),
        )

        results = []

        for index in ranked_indices:
            score = float(scores[index])

            document_tokens = set(self.tokenized_corpus[index])
            if not document_tokens.intersection(tokens):
                continue

            results.append(
                SearchResult(
                    document=self.documents[index],
                    score=score,
                    source="bm25",
                )
            )

            if len(results) >= top_k:
                break

        return results