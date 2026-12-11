import pytest

from src.advanced_agentic_rag.core.models import Document
from src.advanced_agentic_rag.retrieval.bm25 import BM25Retriever


@pytest.fixture
def retriever():
    documents = [
        Document(
            id="doc1",
            content="Python supports object oriented programming",
        ),
        Document(
            id="doc2",
            content="Qdrant is a vector database",
        ),
        Document(
            id="doc3",
            content="Python is used for machine learning",
        ),
    ]

    return BM25Retriever(documents)


def test_relevant_document_ranks_first(retriever):
    results = retriever.search("Python machine learning")

    assert results[0].document.id == "doc3"


def test_top_k(retriever):
    results = retriever.search("Python", top_k=1)

    assert len(results) == 1


def test_no_matching_documents(retriever):
    results = retriever.search("Kubernetes")

    assert results == []


def test_empty_query(retriever):
    assert retriever.search("") == []


def test_duplicate_ids():
    documents = [
        Document(id="1", content="Python"),
        Document(id="1", content="Qdrant"),
    ]

    with pytest.raises(ValueError):
        BM25Retriever(documents)


def test_empty_corpus():
    assert BM25Retriever([]).search("Python") == []


def test_invalid_top_k(retriever):
    with pytest.raises(ValueError):
        retriever.search("Python", top_k=0)

def test_single_document_keyword_match():
    documents = [
        Document(
            id="SEC-104-v2.0",
            content="Audit logs must be retained for 180 days."
        )
    ]

    retriever = BM25Retriever(documents)

    results = retriever.search("audit logs")

    assert len(results) == 1
    assert results[0].document.id == "SEC-104-v2.0"
