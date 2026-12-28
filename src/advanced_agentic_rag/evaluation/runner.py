
from advanced_agentic_rag.evaluation.benchmark_validator import check_benchmark_readiness
from advanced_agentic_rag.retrieval.bm25 import BM25Retriever
from advanced_agentic_rag.evaluation.metrics import mean_reciprocal_rank, recall_at_k, precision_at_k, reciprocal_rank_at_k

def select_retrieval_questions(questions: list[dict]) -> list[dict]:
    questions = [q for q in questions if q.get("expected_behavior") == "retrieve"]
    return questions

def evaluate_question(
    question: dict,
    retriever: BM25Retriever,
    k: int = 5,
) -> dict:
    query = question["question"]
    expected_ids = question["expected_version_ids"]
    status = question["status_filter"]
    question_type = question["type"]
    results = retriever.search(query=query, top_k=k, 
                               status=status,)
    retrieved_ids = [result.document.id for result in results]
    recall_at_k_value = recall_at_k(expected_ids, retrieved_ids, k)
    recall_at_1 = recall_at_k(expected_ids, retrieved_ids, 1)
    recall_at_3 = recall_at_k(expected_ids, retrieved_ids, 3)
    precision_at_k_value = precision_at_k(expected_ids, retrieved_ids, k)
    reciprocal_rank_at_k_value = reciprocal_rank_at_k(expected_ids, retrieved_ids, k)
    return {
        "question_id": question["question_id"],
        "retrieved_ids": retrieved_ids,
        "recall_at_k": recall_at_k_value,
        "precision_at_k": precision_at_k_value,
        "reciprocal_rank_at_k": reciprocal_rank_at_k_value,
        "question_type": question_type,
        "expected_ids": expected_ids,
        "recall_at_1": recall_at_1,
        "recall_at_3": recall_at_3,
    }
    
def evaluate_retrieval_questions(questions: list[dict], retriever: BM25Retriever, k: int = 5,) -> list[dict]:
    questions = select_retrieval_questions(questions)
    incomplete_ids = check_benchmark_readiness(questions)
    if incomplete_ids:
        raise ValueError(f"Incomplete benchmark questions found for IDs: {incomplete_ids}")
    results = [evaluate_question(question, retriever, k) for question in questions]
    return results

def aggregate_evaluation_results(results):
    if not results:
        raise ValueError("No evaluation results to aggregate.")
    question_ids = [result["question_id"] for result in results]
    recall_at_k_values = [result["recall_at_k"] for result in results]
    recall_at_1_values = [result["recall_at_1"] for result in results]
    recall_at_3_values = [result["recall_at_3"] for result in results]
    precision_at_k_values = [result["precision_at_k"] for result in results]
    reciprocal_rank_at_k_values = [result["reciprocal_rank_at_k"] for result in results]
    return {
        "question_count": len(question_ids),
        "recall_at_k": sum(recall_at_k_values) / len(recall_at_k_values),
        "recall_at_1": sum(recall_at_1_values) / len(recall_at_1_values),
        "recall_at_3": sum(recall_at_3_values) / len(recall_at_3_values),
        "precision_at_k": sum(precision_at_k_values) / len(precision_at_k_values),
        "reciprocal_rank_at_k": sum(reciprocal_rank_at_k_values) / len(reciprocal_rank_at_k_values),
    }
