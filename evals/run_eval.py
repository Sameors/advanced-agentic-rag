from pathlib import Path
from advanced_agentic_rag.ingestion.corpus import load_corpus
from advanced_agentic_rag.evaluation.benchmark_validator import validate_benchmark, check_benchmark_readiness
from advanced_agentic_rag.evaluation.golden_loader import load_golden_questions
from advanced_agentic_rag.evaluation.runner import evaluate_retrieval_questions,aggregate_evaluation_results
from advanced_agentic_rag.retrieval.bm25 import BM25Retriever

def main():
    repo_root = Path(__file__).resolve().parents[1]
    corpus_root = repo_root / "data" / "synthetic" / "nexora" 
    golden_benchmark = repo_root / "evals" / "golden_questions.json"
    documents, errors = load_corpus(corpus_root)
    if errors:
            raise ValueError(f"Errors occurred while loading corpus: {errors}")
    questions = load_golden_questions(golden_benchmark)
    validate_benchmark(questions, documents)
    incomplete_ids = check_benchmark_readiness(questions)
    if incomplete_ids:
        print(f"Incomplete retrieval questions: {incomplete_ids}")
        print(f"Number of incomplete questions: {len(incomplete_ids)}")
        raise ValueError(f"Incomplete retrieval questions found: {incomplete_ids}")
    retriever = BM25Retriever(documents)
    evaluation_results = evaluate_retrieval_questions(questions,retriever,k=5,)
    print(f"Documents: {len(documents)}, Questions: {len(questions)}, Evaluated: {len(evaluation_results)}")
    summary = aggregate_evaluation_results(evaluation_results)
    print(summary)
   
if __name__ == "__main__":  
    main()