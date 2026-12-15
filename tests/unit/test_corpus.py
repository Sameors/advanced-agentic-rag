import pytest
from advanced_agentic_rag.ingestion.corpus import discover_markdown_files
from advanced_agentic_rag.ingestion.corpus import load_corpus

def test_discover_markdown_files(tmp_path):
    path = tmp_path / "policy.md"

    path.write_text("Test policy content",encoding="utf-8",)
    runbooks_dir = tmp_path / "runbooks"
    runbooks_dir.mkdir()
    runbook_path  = runbooks_dir / "runbook.md"
    runbook_path.write_text("Test runbook content",encoding="utf-8",)

    files = discover_markdown_files(tmp_path)
    assert len(files) == 2
    file_names = [file.name for file in files]
    assert "policy.md" in file_names
    assert "runbook.md" in file_names

def test_missing_directory_raises_error(tmp_path):
    missing_path  = tmp_path / "missing_documents"
    with pytest.raises(FileNotFoundError):
        discover_markdown_files(missing_path)

def test_empty_directory_returns_empty_list(tmp_path):  
    #empty_dir = tmp_path / "empty"
    #empty_dir.mkdir()
    files = discover_markdown_files(tmp_path)
    assert files == []

def test_load_corpus_continues_after_invalid_document(tmp_path):
    valid_text = """---
            document_id: SEC-104
            version_id: SEC-104-v1.0
            title: Data Retention Policy
            category: Security
            owner: Security Team
            version: "1.0"
            status: active
            access_level: public
            ---
            # Data Retention Policy
            Audit logs are retained for 180 days.
            """
    invalid_text = """---
            version_id: SEC-104-v2.0
            title: Data Retention Policy
            category: Security
            owner: Security Team
            version: "2.0"
            status: active
            access_level: public
            ---
            # Data Retention Policy
            Audit logs are retained for 180 days.
            """
    
    valid_path = tmp_path / "valid.md"
    valid_path.write_text(valid_text, encoding="utf-8")
    invalid_path = tmp_path / "invalid.md"
    invalid_path.write_text(invalid_text, encoding="utf-8")
    documents, errors = load_corpus(tmp_path)
    assert len(documents) == 1
    assert len(errors) == 1
    assert documents[0].id == "SEC-104-v1.0"
    assert errors[0][0] == invalid_path 
    assert "document_id" in errors[0][1]
