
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
    results = retriever.search(query=query, top_k=k, 
                               status=status,)
    retrieved_ids = [result.document.id for result in results]
    recall_at_k_value = recall_at_k(expected_ids, retrieved_ids, k)
    precision_at_k_value = precision_at_k(expected_ids, retrieved_ids, k)
    reciprocal_rank_at_k_value = reciprocal_rank_at_k(expected_ids, retrieved_ids, k)
    return {
        "question_id": question["question_id"],
        "retrieved_ids": retrieved_ids,
        "recall_at_k": recall_at_k_value,
        "precision_at_k": precision_at_k_value,
        "reciprocal_rank_at_k": reciprocal_rank_at_k_value,
    }
    
def evaluate_retrieval_questions(questions: list[dict], retriever: BM25Retriever, k: int = 5,) -> list[dict]:
    questions = select_retrieval_questions(questions)
    incomplete_ids = check_benchmark_readiness(questions)
    if incomplete_ids:
        raise ValueError(f"Incomplete benchmark questions found for IDs: {incomplete_ids}")
    results = [evaluate_question(question, retriever, k) for question in questions]
    return results

def aggregate_evaluation_results(results):
    if not results or len(results) == 0:
        raise ValueError("No evaluation results to aggregate.")
    if results:
        question_ids = [result["question_id"] for result in results]
        recall_at_k_values = [result["recall_at_k"] for result in results]
        precision_at_k_values = [result["precision_at_k"] for result in results]
        reciprocal_rank_at_k_values = [result["reciprocal_rank_at_k"] for result in results]
        return {
            "question_count": len(question_ids),
            "recall_at_k": sum(recall_at_k_values) / len(recall_at_k_values),
            "precision_at_k": sum(precision_at_k_values) / len(precision_at_k_values),
            "reciprocal_rank_at_k": sum(reciprocal_rank_at_k_values) / len(reciprocal_rank_at_k_values),
        }
    return {
        "recall_at_k": 0.0,
        "precision_at_k": 0.0,
        "reciprocal_rank_at_k": 0.0,
    }
