from pathlib import Path
from advanced_agentic_rag.ingestion.corpus import load_corpus
from advanced_agentic_rag.retrieval.bm25 import BM25Retriever

corpus_root = Path(__file__).resolve().parents[3] / "data" / "synthetic" / "nexora"
documents, errors = load_corpus(corpus_root)
if len(errors) > 0 or len(documents) != 40:
    raise ValueError(f"Corpus validation failed: "
                        f"loaded={len(documents)}, expected=40, errors={errors}")
retriever = BM25Retriever(documents)
assert len(retriever.documents) == 40
assert len(retriever.tokenized_corpus) == 40

query = "What is the retention period defined in SEC-104?"
results = retriever.search(query, top_k=5, status="superseded",)
for result in results:
    print(f"Document ID: {result.document.id}, Score: {result.score} ,Status: {result.document.metadata['status']} ,Title: {result.document.metadata['title']}")