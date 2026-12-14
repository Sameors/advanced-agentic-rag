import pytest
from advanced_agentic_rag.ingestion.corpus import discover_markdown_files

def test_discover_markdown_files(tmp_path):
    path = tmp_path / "policy.md"

    path.write_text("Test policy content",encoding="utf-8",)
    runbooks_dir = tmp_path / "runbooks"
    runbooks_dir.mkdir()
    runbook_path  = runbooks_dir / "runbook.md"
    runbook_path .write_text("Test runbook content",encoding="utf-8",)

    files = discover_markdown_files(tmp_path)
    assert len(files) == 2
    file_names = [file.name for file in files]
    assert "policy.md" in file_names
    assert "runbook.md" in file_names
