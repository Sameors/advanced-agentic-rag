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
#for result in results:
    #print(f"Document ID: {result.document.id}, Score: {result.score} ,Status: {result.document.metadata['status']} ,Title: {result.document.metadata['title']}")

#################################################################################################

query = "What operational steps and controls are required during Nexora's data classification workflow?"
results = retriever.search(query, top_k=5, status="active",)
print("Index 1 document:", retriever.documents[1].id)
for result in results:
    print(f"Document ID: {result.document.id}, Score: {result.score} ,Status: {result.document.metadata['status']} ,Title: {result.document.metadata['title']}")
for index, document in enumerate(retriever.documents):
    if document.id == "SEC-108-v1.0":
        #print("Found SEC-108 at index:", index)
        document_tokens  = retriever.tokenized_corpus[index]
        #print(f"Tokenized corpus for {document.id}: {document_tokens}")
query_token_set = set(retriever._tokenize(query))
document_token_set = set(document_tokens)
common_tokens = query_token_set & document_token_set
print(f"Matching tokens:", sorted(common_tokens))

query_tokens = retriever._tokenize(query)
scores = retriever.bm25.get_scores(query_tokens)

for index, document in enumerate(retriever.documents):
    if document.id == "FAQ-602-v1.0":
        print("FAQ-602 index:", index)
        print("FAQ-602 token count:", len(retriever.tokenized_corpus[index]))
        print("FAQ-602 score:", scores[index])

terms = [
    "classification",
    "workflow",
    "controls",
    "operational",
    "data",
]

for term in terms:
    print(term, retriever.bm25.idf.get(term))

for term in terms:
    document_frequency = sum(
        1
        for tokens in retriever.tokenized_corpus
        if term in tokens
    )
    print(f"{term}: DF={document_frequency}")