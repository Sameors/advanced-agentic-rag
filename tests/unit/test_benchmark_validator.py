import pytest
from advanced_agentic_rag.core.models import Document
from advanced_agentic_rag.evaluation.benchmark_validator import validate_benchmark , check_benchmark_readiness

def test_rejects_nonexistent_expected_document():
    documents = [
    Document(
        id="SEC-104-v1.0",
        content="Audit logs retained for 90 days",
        metadata={"status": "superseded"},
    ),
    Document(
        id="SEC-104-v2.0",
        content="Audit logs retained for 180 days",
        metadata={"status": "active"},
    ),
    ]
    
    questions = [  
        {"question_id": "EXA-01", "question": "What is the current retention period?","expected_version_ids":["SEC-999-v1.0"] , "status_filter": "active"}
    ]
    
    with pytest.raises(
    ValueError,
    match="Expected document not found: SEC-999-v1.0",
        ):
        validate_benchmark(questions, documents)

def test_rejects_expected_document_with_wrong_status():
    documents = [
        Document(
            id="SEC-104-v1.0",
            content="Audit logs retained for 90 days",
            metadata={"status": "superseded"},
        ),
        Document(
            id="SEC-104-v2.0",
            content="Audit logs retained for 180 days",
            metadata={"status": "active"},
        ),
    ]

    questions = [
        {"question_id": "EXA-01", "question": "What is the current retention period?", "expected_version_ids": ["SEC-104-v1.0"], "status_filter": "active"}
    ]

    with pytest.raises(
        ValueError,
        match="Expected document status mismatch: SEC-104-v1.0",
    ):
        validate_benchmark(questions, documents)
        
def test_accepts_valid_benchmark():
    documents = [
        Document(
            id="SEC-104-v1.0",
            content="Audit logs retained for 90 days",
            metadata={"status": "superseded"},
        ),
        Document(
            id="SEC-104-v2.0",
            content="Audit logs retained for 180 days",
            metadata={"status": "active"},
        ),
    ]

    questions = [
        {"question_id": "EXA-01", "question": "What is the current retention period?", "expected_version_ids": ["SEC-104-v2.0"], "status_filter": "active"}
    ]
    assert validate_benchmark(questions, documents) is None
    
def test_reports_incomplete_retrieval_questions():
    questions = [
        {"question_id": "EXA-01", "expected_behavior": "retrieve", "expected_version_ids": ["SEC-104-v2.0"]},
        {"question_id": "SEM-01", "expected_behavior": "retrieve", "expected_version_ids": []},
        {"question_id": "MUL-01", "expected_behavior": "retrieve", "expected_version_ids": []},
        {"question_id": "AMB-01", "expected_behavior": "clarify", "expected_version_ids": []}
    ]

    incomplete_ids = check_benchmark_readiness(questions)
    assert ["SEM-01", "MUL-01"] == incomplete_ids