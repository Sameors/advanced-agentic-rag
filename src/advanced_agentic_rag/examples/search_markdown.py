from pathlib import Path

from advanced_agentic_rag.ingestion.markdown import (
    load_markdown_document,
)
from advanced_agentic_rag.retrieval.bm25 import BM25Retriever


path = Path(
    "data/synthetic/nexora/policies/SEC-104-v2.0.md"
)

document = load_markdown_document(path)

retriever = BM25Retriever([document])

results = retriever.search(
    query="audit logs retention",
    top_k=5,
)
#print("Loaded document:", document.id)
#print("Document content:", document.content[:100])
#print("Search results:", results)

for result in results:
    print("Document:", result.document.id)
    print("Score:", result.score)
    print("Title:", result.document.metadata["title"])