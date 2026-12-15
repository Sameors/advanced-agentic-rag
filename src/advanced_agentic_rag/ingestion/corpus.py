from pathlib import Path
from advanced_agentic_rag.core.models import Document
from advanced_agentic_rag.ingestion.markdown import load_markdown_document

def discover_markdown_files(root: Path) -> list[Path]:
    if root.exists():
        if  root.is_dir():
            results = sorted(root.rglob("*.md"))
        else: 
           raise NotADirectoryError("NotADirectoryError") 
    else:
        raise FileNotFoundError("FileNotFoundError")
    return results

def load_corpus(root: Path) -> tuple[list[Document], list[tuple[Path, str]]]:
    documents = []
    errors = []
    files = discover_markdown_files(root)
    for file in files:
        try:
            document = load_markdown_document(file)
            documents.append(document)
        except Exception as e:
            errors.append((file, str(e)))
    return documents, errors