from pathlib import Path
from advanced_agentic_rag.ingestion.corpus import load_corpus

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
