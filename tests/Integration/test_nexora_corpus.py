from pathlib import Path
from advanced_agentic_rag.ingestion.corpus import load_corpus
from advanced_agentic_rag.evaluation.benchmark_validator import validate_benchmark, check_benchmark_readiness
from advanced_agentic_rag.evaluation.golden_loader import load_golden_questions
from advanced_agentic_rag.evaluation.runner import evaluate_retrieval_questions,aggregate_evaluation_results, select_retrieval_questions
from advanced_agentic_rag.retrieval.bm25 import BM25Retriever

def test_nexora_corpus_loads_successfully():
    repo_root = Path(__file__).resolve().parents[2]
    corpus_root = repo_root / "data" / "synthetic" / "nexora" 
    documents, errors = load_corpus(corpus_root)
    document_ids = [doc.id for doc in documents]
    unique_ids = set(document_ids)  
    assert len(unique_ids) == len(documents)    
    assert len(documents) == 40
    assert len(errors) == 0 
    assert "SEC-104-v1.0" in document_ids
    assert "SEC-104-v2.0" in document_ids

def test_nexora_benchmark_integration():
    repo_root = Path(__file__).resolve().parents[2]
    corpus_root = repo_root / "data" / "synthetic" / "nexora" 
    golden_benchmark = repo_root / "evals" / "golden_questions.json"
    documents, errors = load_corpus(corpus_root)
    questions = load_golden_questions(golden_benchmark)
    assert len(errors) == 0
    assert len(documents) == 40
    assert len(questions) == 25
    validate_benchmark(questions, documents)
    incomplete_ids = check_benchmark_readiness(questions)
    print(f"Incomplete retrieval questions: {incomplete_ids}")
    print(f"Number of incomplete questions: {len(incomplete_ids)}")
    retriever = BM25Retriever(documents)
    retrieval_questions = select_retrieval_questions(questions)
    assert len(retrieval_questions) == 15
    evaluation_results = evaluate_retrieval_questions(questions,retriever,k=5,)
    for result in evaluation_results:
        print(result)
    summary = aggregate_evaluation_results(evaluation_results)
    print(summary)
    
