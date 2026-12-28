"""Demo for episode 1 of RAG Explained.

Run from the root of the advanced-agentic-rag repository:

    python demo/demo_ep01.py 1        search every version (old policy ranks first)
    python demo/demo_ep01.py 2        search active documents only
    python demo/demo_ep01.py 3        same question in everyday words (search fails)
    python demo/demo_ep01.py test     check which documents 15 test questions find
    python demo/demo_ep01.py ask "your own question"

Every step is retrieval only. Nothing here calls a model or writes an answer.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from advanced_agentic_rag.evaluation.runner import evaluate_retrieval_questions
from advanced_agentic_rag.ingestion.corpus import load_corpus
from advanced_agentic_rag.retrieval.bm25 import BM25Retriever

CORPUS = Path("data/synthetic/nexora")
QUESTIONS = Path("demo/golden_questions_ep01_ep02.json")
QUESTION = "What is Nexora's audit log retention period?"
REPHRASED = "How long does Nexora keep audit logs?"


def show(retriever, question, status=None, top_k=3):
    print(f"\nQuestion: {question}")
    print(f"Filter:   {'status = ' + status if status else 'none'}\n")
    results = retriever.search(question, top_k=top_k, status=status)
    for rank, result in enumerate(results, start=1):
        meta = result.document.metadata
        print(
            f"{rank}. {result.document.id:<13} {result.score:>8.4f}  "
            f"{meta['status']:<11} {meta['title']}"
        )
    print()


def show_test(retriever):
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]
    expected = {q["question_id"]: q["expected_version_ids"] for q in questions}
    results = evaluate_retrieval_questions(questions, retriever, k=5)
    print("\nIs the expected document in the top 5?\n")
    for result in results:
        recall = result["recall_at_k"]
        verdict = "found" if recall == 1 else "MISSED" if recall == 0 else "partly"
        question_id = result["question_id"]
        print(f"{question_id:<8} {verdict:<7} {', '.join(expected[question_id])}")
    found = sum(result["recall_at_k"] == 1 for result in results)
    print(f"\nFound: {found} of {len(results)}\n")


def main():
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    if step not in {"1", "2", "3", "test", "ask"} or (step == "ask" and len(sys.argv) < 3):
        sys.exit(__doc__)
    if not CORPUS.is_dir():
        sys.exit("Run this from the root of the advanced-agentic-rag repository.")

    documents, errors = load_corpus(CORPUS)
    if errors:
        sys.exit(f"Some documents failed to load: {errors}")
    retriever = BM25Retriever(documents)

    if step == "1":
        show(retriever, QUESTION)
    elif step == "2":
        show(retriever, QUESTION, status="active")
    elif step == "3":
        show(retriever, REPHRASED, status="active")
        ranked = retriever.search(REPHRASED, top_k=len(documents), status="active")
        ids = [result.document.id for result in ranked]
        position = ids.index("SEC-104-v2.0") + 1
        print(f"SEC-104-v2.0 is number {position} of {len(ids)} active documents\n")
    elif step == "ask":
        show(retriever, " ".join(sys.argv[2:]), status="active", top_k=5)
    else:
        show_test(retriever)


if __name__ == "__main__":
    main()
