
import pytest

from advanced_agentic_rag.core.models import Document
from advanced_agentic_rag.evaluation.runner import aggregate_evaluation_results, select_retrieval_questions
from advanced_agentic_rag.retrieval.bm25 import BM25Retriever
from advanced_agentic_rag.evaluation.runner import evaluate_question
from advanced_agentic_rag.evaluation.runner import evaluate_retrieval_questions


def test_select_retrieval_questions():
    questions = [
        {"question_id": 1, "expected_behavior": "retrieve"},
        {"question_id": 2, "expected_behavior": "generation"},
        {"question_id": 3, "expected_behavior": "retrieve"},
    ]
    expected = [
        {"question_id": 1, "expected_behavior": "retrieve"},
        {"question_id": 3, "expected_behavior": "retrieve"},
    ]
    result = select_retrieval_questions(questions)
    assert result == expected
    
def test_evaluate_question():
    Documents = [
        Document(id="SEC-104-v1.0",content="Audit logs retained for 90 days", metadata={"status": "superseded"}),
        Document(id="SEC-104-v2.0",content="Audit logs retained for 180 days", metadata={"status": "active"}),
        Document(id="SEC-106-v1.0",content="Incident reporting policy", metadata={"status": "active"}),
        ]
    retriever = BM25Retriever(documents=Documents)
    question = {
        "question_id": "EXA-01",
        "question": "Audit logs retention",
        "expected_version_ids": ["SEC-104-v2.0"],
        "status_filter": "active",
        "expected_behavior": "retrieve",
        "type": "exact_identifier",
    }
    result = evaluate_question(question, retriever, k=5)
    assert result["question_id"] == "EXA-01"
    assert "SEC-104-v2.0" in result["retrieved_ids"]
    assert "SEC-104-v1.0" not in result["retrieved_ids"]
    assert result["recall_at_k"] == 1.0
    assert result["precision_at_k"] == 0.2
    assert result["reciprocal_rank_at_k"] == 1.0
    assert result["question_type"] == "exact_identifier"
    assert result["expected_ids"] == ["SEC-104-v2.0"]
    assert result["recall_at_1"] == 1.0
    assert result["recall_at_3"] == 1.0

    
def test_evaluate_retrieval_questions_complete():
    questions = [
        {
             "question_id": "EXA-01",
             "question": "Audit logs retention",
             "expected_version_ids": ["SEC-104-v2.0"],
             "status_filter": "active",
             "expected_behavior": "retrieve",
             "type": "exact_identifier",
         },
        {
             "question_id": "AMB-01",
             "question": "Audit logs retention",
             "expected_version_ids": [],
             "status_filter": "active",
             "expected_behavior": "clarify",
             "type": "ambiguous",
         },
        {
            "question_id": "EXA-02",
            "question": "Audit logs retention",
            "expected_version_ids": ["SEC-104-v1.0"],
            "status_filter": "superseded",
            "expected_behavior": "retrieve",
            "type": "exact_identifier",
        },
        ]
    retriever = BM25Retriever(documents=[
        Document(id="SEC-104-v1.0",content="Audit logs retained for 90 days", metadata={"status": "superseded"}),
        Document(id="SEC-104-v2.0",content="Audit logs retained for 180 days", metadata={"status": "active"}),
        Document(id="SEC-106-v1.0",content="Incident reporting policy", metadata={"status": "active"}),
    ])
    results = evaluate_retrieval_questions(questions, retriever, k=5)
    assert len(results) == 2
    assert [result["question_id"] for result in results] == ["EXA-01", "EXA-02"]

def test_evaluate_retrieval_questions_rejects_incomplete():
    questions = [
        {
            "question_id": "EXA-01",
            "question": "Audit logs retention",
            "expected_version_ids": ["SEC-104-v2.0"],
            "status_filter": "active",
            "expected_behavior": "retrieve",
        },
        {
            "question_id": "SEM-01",
            "question": "Audit logs retention",
            "expected_version_ids": [],
            "status_filter": "active",
            "expected_behavior": "retrieve",
        },
         {
            "question_id": "EXA-02",
            "question": "Audit logs retention",
            "expected_version_ids": ["SEC-104-v1.0"],
            "status_filter": "active",
            "expected_behavior": "retrieve",
        },
    ]
    retriever = BM25Retriever(documents=[
        Document(id="SEC-104-v1.0",content="Audit logs retained for 90 days", metadata={"status": "superseded"}),
        Document(id="SEC-104-v2.0",content="Audit logs retained for 180 days", metadata={"status": "active"}),
        Document(id="SEC-106-v1.0",content="Incident reporting policy", metadata={"status": "active"}),
    ])
    with pytest.raises(ValueError, match="SEM-01"):
        evaluate_retrieval_questions(questions, retriever, k=5)
        
    #results = evaluate_retrieval_questions(questions, retriever, k=5)
    #assert all(result["question_id"] != "AMB-01" for result in results)

def test_aggregate_evaluation_results():
    results = [
        {
            "question_id": "EXA-01",
            "retrieved_ids": ["SEC-104-v2.0"],
            "recall_at_k": 1.0,
            "precision_at_k": 0.2,
            "reciprocal_rank_at_k": 1.0,
            "recall_at_1": 1.0,
            "recall_at_3": 1.0,
        },
        {
            "question_id": "SEM-01",
            "retrieved_ids": ["SEC-104-v1.0"],
            "recall_at_k": 0.5,
            "precision_at_k": 0.2,
            "reciprocal_rank_at_k": 0.5,
            "recall_at_1": 0.0,
            "recall_at_3": 0.5,
        },
        {
            "question_id": "MUL-01",
            "retrieved_ids": ["SEC-104-v1.0"],
            "recall_at_k": 0.0,
            "precision_at_k": 0.0,
            "reciprocal_rank_at_k": 0.0,
            "recall_at_1": 0.0,
            "recall_at_3": 0.0,
        },
    ]
    aggregated = aggregate_evaluation_results(results)
    assert aggregated["recall_at_k"] == pytest.approx(0.5, rel=1e-2)
    assert aggregated["recall_at_1"] == pytest.approx(0.3333, rel=1e-2)
    assert aggregated["recall_at_3"] == pytest.approx(0.5, rel=1e-2)
    assert aggregated["precision_at_k"] == pytest.approx(0.1333, rel=1e-2)
    assert aggregated["reciprocal_rank_at_k"] == pytest.approx(0.5, rel=1e-2)

