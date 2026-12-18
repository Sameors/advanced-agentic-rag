from advanced_agentic_rag.core.models import Document

def validate_benchmark(questions: list[dict], documents: list[Document]) -> None:
    documents_by_id = {doc.id: doc for doc in documents}
    for question in questions:
        for expected_version_id in question.get("expected_version_ids", []):
            if expected_version_id not in documents_by_id:
                raise ValueError(f"Expected document not found: {expected_version_id}")
            expected_status = question.get("status_filter")
            if expected_status is not None and expected_status and documents_by_id[expected_version_id].metadata.get("status") != expected_status:
                raise ValueError(f"Expected document status mismatch: {expected_version_id}")

def check_benchmark_readiness(questions: list[dict]) -> list[str]:
    incomplete_ids = []
    for question in questions:
        if question.get("expected_behavior") == "retrieve" and not question.get("expected_version_ids"):
            incomplete_ids.append(question["question_id"])
    return incomplete_ids