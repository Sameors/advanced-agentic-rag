import pytest

from advanced_agentic_rag.core.models import Document
from advanced_agentic_rag.retrieval.bm25 import BM25Retriever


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

def test_empty_documents_are_excluded():
    documents = [
        Document(
            id="DOC-001",
            content="Python programming"
        ),
        Document(
            id="DOC-002",
            content=""
        ),
        Document(
            id="DOC-003",
            content="Qdrant vector database"
        ),
    ]

    retriever = BM25Retriever(documents)

    assert len(retriever.documents) == 2
    assert retriever.documents[0].id == "DOC-001"
    assert retriever.documents[1].id == "DOC-003"
    assert len(retriever.tokenized_corpus) == 2

def test_duplicate_document_ids_raise_error():
    documents = [
        Document(
            id="DOC-001",
            content="Python programming"
        ),
        Document(
            id="DOC-001",
            content="Qdrant vector database"
        ),
    ]

    with pytest.raises(ValueError,match="Duplicate document IDs found"):
        BM25Retriever(documents)

    
def test_all_empty_documents_raise_error():
    documents = [
        Document(
            id="DOC-001",
            content=""
        ),
        Document(
            id="DOC-002",
            content="    "
        ),
    ]

    with pytest.raises(ValueError,match="no valid documents found"):
        BM25Retriever(documents)

def test_tokenizer_preserves_enterprise_identifiers():

    indx_result = BM25Retriever._tokenize("SEC-104")
    assert indx_result == ["sec-104", "sec", "104"]

def test_tokenizer_rejects_partial_identifier_matches():

    indx_result = BM25Retriever._tokenize("XSEC-1045")
    assert "sec-104" not in indx_result

def test_tokenizer_preserves_system_identifiers():

    indx_result = BM25Retriever._tokenize("SYS-IDM")
    assert "sys-idm" in indx_result

def test_exact_identifier_ranks_first():
    documents = [
        Document(id="DOC-001", content="Security policy SEC-104 defines data retention"),
        Document(id="DOC-002", content="Security policy SEC-205 defines authentication"),
        Document(id="DOC-003", content="API specification API-104 defines authentication"),
    ]

    retriever = BM25Retriever(documents)
    results = retriever.search("SEC-104")
    for result in results:
        print(result.document.id)
        print(result.score)
        print(result.source)


def test_search_filters_by_status():
    documents = [
        Document(id="SEC-104-v1.0", content="Audit logs retained for 90 days", metadata={"status": "superseded"}),
        Document(id="SEC-104-v2.0", content="Audit logs retained for 180 days", metadata={"status": "active"}),
        Document(id="SEC-105-v1.0", content="IdentityHub authentication policy", metadata={"status": "active"}),
    ]

    retriever = BM25Retriever(documents)
    results = retriever.search("Audit logs retention", status="active")
    assert all(result.document.metadata["status"] == "active" for result in results)
    
def test_search_filters_superseded_documents():
    documents = [
        Document(id="SEC-104-v1.0", content="Audit logs retained for 90 days", metadata={"status": "superseded"}),
        Document(id="SEC-104-v2.0", content="Audit logs retained for 180 days", metadata={"status": "active"}),
        Document(id="SEC-105-v1.0", content="IdentityHub authentication policy", metadata={"status": "active"}),
    ]

    retriever = BM25Retriever(documents)
    results = retriever.search("Audit logs retention", status="superseded")
    assert all(result.document.metadata["status"] == "superseded" for result in results)
    assert any(result.document.id == "SEC-104-v1.0" for result in results)
    assert all(result.document.id != "SEC-104-v2.0" for result in results)
    
def test_stemming_cleans_document_and_query():
    documents = [Document(id="doc1", content="refund policy")]

    plain = BM25Retriever(documents)
    assert plain.search("policies") == []

    stemmed = BM25Retriever(documents, stemming=True)
    results = stemmed.search("policies")
    assert results[0].document.id == "doc1"
    
def test_question_with_only_stopwords_returns_nothing():
    documents = [Document(id="doc1", content="Restart it after the update")]

    plain = BM25Retriever(documents)
    search = plain.search("Is it there?")
    assert search[0].document.id == "doc1"

    cleaned = BM25Retriever(documents, stopwords=True)
    results = cleaned.search("Is it there?")
    assert results == []