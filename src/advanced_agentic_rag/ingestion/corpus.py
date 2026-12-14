def discover_markdown_files(root: Path) -> list[Path]:
    if root.exists():
        if  root.is_dir():
            results = sorted(root.rglob("*.md"))
        else: 
           raise ValueError("NotADirectoryError") 
    else:
        raise ValueError("FileNotFoundError")
    return results