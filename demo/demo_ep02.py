"""Demo for episode 2 of RAG Explained.

Run from the root of the advanced-agentic-rag repository:

    python demo/demo_ep02.py corpus      list the 40 documents
    python demo/demo_ep02.py questions   list the 15 questions and the expected documents
    python demo/demo_ep02.py test        run the 15 questions
    python demo/demo_ep02.py rank        rank every document for one missed question
    python demo/demo_ep02.py words       what each word of that question is worth
    python demo/demo_ep02.py without     remove two copied words, then rank and test again
    python demo/demo_ep02.py gentler     rank with a formula that never goes below zero
    python demo/demo_ep02.py small       the same test on only 5 documents

Search only: nothing here calls a model. No file in the repository is changed.
"""

import json
import math
import sys
import textwrap
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from advanced_agentic_rag.ingestion.corpus import load_corpus
from advanced_agentic_rag.retrieval.bm25 import BM25Retriever

CORPUS = Path("data/synthetic/nexora")
QUESTIONS = Path("demo/golden_questions_ep01_ep02.json")
QUESTION_ID = "SEM-04"
FIVE = ["SEC-104-v2.0", "SEC-105-v1.0", "SEC-106-v1.0", "SEC-107-v1.0", "SEC-108-v1.0"]
COPIED = "confirms its version and classification"


def show_corpus(documents):
    folders = {}
    for document in documents:
        folder = Path(document.metadata["source_path"]).parent.name
        folders.setdefault(folder, []).append(document)
    for folder, members in folders.items():
        print(f"\n{folder} ({len(members)})")
        for document in members:
            print(f"  {document.id:<14}{document.metadata['title']}")
    print(f"\n{len(documents)} documents\n")


def show_questions(questions, titles):
    for q in questions:
        print(f"\n{q['question_id']}  {q['question']}")
        for expected in q["expected_version_ids"]:
            print(f"        expected: {titles[expected]} ({expected})")
    print(f"\n{len(questions)} questions\n")


def run_test(retriever, questions, titles):
    print("\nIs the expected document in the first 5 results?\n")
    found = 0
    for q in questions:
        results = retriever.search(q["question"], top_k=5, status=q["status_filter"])
        ok = set(q["expected_version_ids"]) <= {r.document.id for r in results}
        found += ok
        expected = " + ".join(titles[e] for e in q["expected_version_ids"])
        print(f"{q['question_id']}  {'found' if ok else 'MISSED':<8}{expected}")
    print(f"\nFound: {found} of {len(questions)}\n")


def show_ranking(retriever, question):
    print("\n" + textwrap.fill(question["question"], 60) + "\n")
    results = retriever.search(question["question"], top_k=len(retriever.documents), status="active")
    for place, r in enumerate(results, start=1):
        mark = "  <-- expected" if r.document.id in question["expected_version_ids"] else ""
        print(f"{place:>2}. {r.score:>8.4f}  {r.document.metadata['title']}{mark}")
    print(f"\n{len(results)} active documents\n")


def show_words(retriever, question):
    if retriever.bm25 is None:
        raise ValueError("word analysis requires a non-empty corpus")

    total = len(retriever.documents)
    print(f"\n{'word':<16}{'in documents':<16}value\n")
    for word in ["retention"] + list(dict.fromkeys(retriever._tokenize(question["question"]))):
        count = sum(word in frequencies for frequencies in retriever.bm25.doc_freqs)
        value = f"{retriever.bm25.idf[word]:.4f}" if count else "not in any document"
        print(f"{word:<16}{f'{count} of {total}':<16}{value}")
        if word == "retention":
            print("  (from the last video)\n")
    print()


def without_two_words(documents):
    count = sum(COPIED in d.content for d in documents)
    print(f'\n"{COPIED}" is in {count} of {len(documents)} documents.')
    print('Now without "and classification", in memory only:')
    return [replace(d, content=d.content.replace(COPIED, "confirms its version")) for d in documents]


def gentler(documents):
    """Same search, but a word that is everywhere scores close to zero, never below it."""
    retriever = BM25Retriever(documents)
    if retriever.bm25 is None:
        raise ValueError("BM25 adjustment requires a non-empty corpus")

    n = len(retriever.documents)
    for word in retriever.bm25.idf:
        count = sum(word in frequencies for frequencies in retriever.bm25.doc_freqs)
        retriever.bm25.idf[word] = math.log(1 + (n - count + 0.5) / (count + 0.5))
    return retriever


def main():
    step = sys.argv[1] if len(sys.argv) == 2 else ""
    if step not in {"corpus", "questions", "test", "rank", "words", "without", "gentler", "small"}:
        sys.exit(__doc__)
    if not CORPUS.is_dir():
        sys.exit("Run this from the root of the advanced-agentic-rag repository.")

    documents, errors = load_corpus(CORPUS)
    if errors:
        sys.exit(f"Some documents failed to load: {errors}")
    titles = {d.id: d.metadata["title"] for d in documents}
    questions = [
        q for q in json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]
        if q["expected_version_ids"]
    ]
    question = next(q for q in questions if q["question_id"] == QUESTION_ID)
    retriever = BM25Retriever(documents)

    if step == "corpus":
        show_corpus(documents)
    elif step == "questions":
        show_questions(questions, titles)
    elif step == "test":
        run_test(retriever, questions, titles)
    elif step == "rank":
        show_ranking(retriever, question)
    elif step == "words":
        show_words(retriever, question)
    elif step == "without":
        edited = BM25Retriever(without_two_words(documents))
        show_ranking(edited, question)
        run_test(edited, questions, titles)
    elif step == "gentler":
        show_ranking(gentler(documents), question)
    else:
        five = BM25Retriever([d for d in documents if d.id in FIVE])
        # Only the questions whose expected documents are among the five.
        possible = [q for q in questions if set(q["expected_version_ids"]) <= set(FIVE)]
        run_test(five, possible, titles)
        show_ranking(five, question)


if __name__ == "__main__":
    main()
