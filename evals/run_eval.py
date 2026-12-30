import argparse
from pathlib import Path
from advanced_agentic_rag.ingestion.corpus import load_corpus
from advanced_agentic_rag.evaluation.benchmark_validator import validate_benchmark, check_benchmark_readiness
from advanced_agentic_rag.evaluation.golden_loader import load_golden_questions
from advanced_agentic_rag.evaluation.runner import evaluate_retrieval_questions,aggregate_evaluation_results
from advanced_agentic_rag.retrieval.bm25 import BM25Retriever
import json
import subprocess
from datetime import date
import sys

def main():
    repo_root = Path(__file__).resolve().parents[1]
    corpus_root = repo_root / "data" / "synthetic" / "nexora" 
    golden_benchmark = repo_root / "evals" / "golden_questions.json"
    parser = argparse.ArgumentParser()
    parser.add_argument("name", nargs="?")                    
    parser.add_argument("--stopwords", action="store_true")
    parser.add_argument("--stemming", action="store_true")
    args = parser.parse_args()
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
    retriever = BM25Retriever(documents, stopwords=args.stopwords, stemming=args.stemming)
    evaluation_results = evaluate_retrieval_questions(questions,retriever,k=5,)
    print(f"Documents: {len(documents)}, Questions: {len(questions)}, Evaluated: {len(evaluation_results)}")
    question_types = ["all", "exact_identifier" ,"semantic",  "multi_hop",]
    rows = []
    for t in question_types:
        if t == "all":
            row_results = aggregate_evaluation_results(evaluation_results)
        else:
            filtered_results = [q for q in evaluation_results if q["question_type"] == t]
            row_results = aggregate_evaluation_results(filtered_results)
        row_results["type"] = t
        rows.append(row_results)
  
    if args.name:
        file_name = args.name.removesuffix(".json")
        baseline_path = repo_root / "evals" / "results" / f"{file_name}.json"
        if not baseline_path.exists():
            commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True, 
                                             cwd=repo_root).strip()
            baseline = {"search": "bm25","k": 5,"commit": commit,"date": date.today().isoformat(),
                        "summary": rows,"results": evaluation_results,"stopwords": args.stopwords, 
                        "stemming": args.stemming}
            baseline_path.write_text(json.dumps(baseline, indent=2), encoding="utf-8")
        else:
            raise ValueError(f"File already exists: {baseline_path}")
    return rows

def print_row(row):
    print(f"{row['type']:<18}{row['question_count']:>6}{row['recall_at_1']:>10.1%}"
          f"{row['recall_at_3']:>10.1%}{row['recall_at_k']:>10.1%}"
          f"{row['reciprocal_rank_at_k']:>8.3f}")
   
if __name__ == "__main__":  
    
    rows = main()
    print(f"{'Type':<18}{'Count':>6}{'Recall@1':>10}{'Recall@3':>10}{'Recall@5':>10}{'MRR@5':>8}")
    for row in rows:
        print_row(row)