from advanced_agentic_rag.ingestion.corpus import load_corpus
from advanced_agentic_rag.retrieval.bm25 import BM25Retriever
import math
from pathlib import Path
from advanced_agentic_rag.evaluation.golden_loader import load_golden_questions
from advanced_agentic_rag.evaluation.runner import aggregate_evaluation_results, evaluate_retrieval_questions

#from tests.unit.test_bm25 import retriever
CORPUS = Path("data/synthetic/nexora")



def gentler(documents,stopwords):
    """Same search, but a word that is everywhere scores close to zero, never below it."""
    retriever = BM25Retriever(documents,stopwords=stopwords)
    if retriever.bm25 is None:
        raise ValueError("BM25 adjustment requires a non-empty corpus")

    n = len(retriever.documents)
  
    for word in retriever.bm25.idf:
            count = sum(word in frequencies for frequencies in retriever.bm25.doc_freqs)
            retriever.bm25.idf[word] = math.log(1 + (n - count + 0.5) / (count + 0.5))
    return retriever

def policy_place(retriever):
    
    results = retriever.search("What operational steps and controls are required during Nexora's data classification workflow?"
                               ,top_k=40,status="active")
    for idx, result in enumerate(results, start=1):
        if result.document.id == "SEC-108-v1.0":
            return idx

def recall_at_5(retriever):
    repo_root = Path(__file__).resolve().parents[1]
    golden_benchmark = repo_root / "evals" / "golden_questions.json"
    questions = load_golden_questions(golden_benchmark)
    evaluation_results = evaluate_retrieval_questions(questions,retriever,k=5,)
    row_results = aggregate_evaluation_results(evaluation_results)
    return row_results["recall_at_k"]
    
    
def main():
    
    documents, errors = load_corpus(CORPUS)
    for stopwords in (False, True):
        retriever = gentler(documents, stopwords)
        if not stopwords:
            print(f"Step 1: Lucene's formula, with stopwords")
        else:
            print(f"Step 2: Lucene's formula, without stopwords")
        print(f"Place of the policy: {policy_place(retriever)}") 
        print(f"Recall at 5: {recall_at_5(retriever):>.1%}")
    
    
if __name__ == "__main__":
    main()
    