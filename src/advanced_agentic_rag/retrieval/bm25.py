import re
from collections.abc import Sequence
from advanced_agentic_rag.retrieval.text_cleaning import clean_tokens
        
from rank_bm25 import BM25Okapi

from advanced_agentic_rag.core.models import Document, SearchResult


class BM25Retriever:
    """Keyword-based document retriever using Okapi BM25."""

    def __init__(self, documents: Sequence[Document], stemming: bool = False, stopwords: bool = False):
        self.documents = []
        self.tokenized_corpus = []
        self.stopwords = stopwords
        self.stemming = stemming
        
        for doc in documents:
            tokens = self._tokenize(doc.content)
            tokens = clean_tokens(tokens, stopwords=self.stopwords, stemming=self.stemming)
            
            if tokens:
                self.documents.append(doc)
                self.tokenized_corpus.append(tokens)

        document_ids = [doc.id for doc in self.documents]
        if len(document_ids) != len(set(document_ids)):
            raise ValueError("Duplicate document IDs found")
            
        if len(documents) > 0 and len(self.documents) == 0:
            raise ValueError("no valid documents found")

        if len(self.documents) > 0:
            self.bm25 = (
                BM25Okapi(self.tokenized_corpus)
            )
        else:
            self.bm25 = None

    @staticmethod
    def _tokenize(text: str) -> list:
        """Normalize text into lowercase word tokens."""
        normalized_text = text.lower()
        numeric_identifiers = re.findall(r"\b[a-z]{3}-\d{3}\b", normalized_text) 
        system_identifiers = re.findall(r"\bsys-[a-z]{3,4}\b", normalized_text)
        words = re.findall(r"\w+", normalized_text)
        return numeric_identifiers + system_identifiers + words

    def search(
        self,
        query: str,
        top_k: int = 5,
        status: str | None = None,
    ) -> list:
    
        if top_k <= 0:
            raise ValueError("top_k must be positive")

        if self.bm25 is None:
            return []

        tokens = self._tokenize(query)
        tokens = clean_tokens(tokens, stopwords=self.stopwords, stemming=self.stemming)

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
            
            document = self.documents[index]
            if status is not None and document.metadata.get("status") != status:
                continue

            results.append(
                SearchResult(
                    document=document,
                    score=score,
                    source="bm25",
                )
            )

            if len(results) >= top_k:
                break

        return results