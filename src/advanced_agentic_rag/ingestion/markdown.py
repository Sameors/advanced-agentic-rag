from pathlib import Path
from typing import Any

import yaml

from advanced_agentic_rag.core.models import Document


REQUIRED_FIELDS = {
    "document_id",
    "version_id",
    "title",
    "category",
    "owner",
    "version",
    "status",
    "access_level",
}


def parse_front_matter(
    text: str,
) -> tuple[dict[str, Any], str]:
    """Separate YAML metadata from Markdown content."""

    lines = text.splitlines()

    if not lines or lines[0].strip() != "---":
        raise ValueError("Missing YAML front matter")

    closing_index = next(
        (
            index
            for index in range(1, len(lines))
            if lines[index].strip() == "---"
        ),
        None,
    )

    if closing_index is None:
        raise ValueError("Missing closing YAML delimiter")

    yaml_text = "\n".join(lines[1:closing_index])
    content = "\n".join(lines[closing_index + 1:]).strip()

    metadata = yaml.safe_load(yaml_text)

    if not isinstance(metadata, dict):
        raise ValueError("YAML metadata must be a mapping")

    return metadata, content


def validate_metadata(metadata: dict[str, Any]) -> None:
    """Validate required document metadata."""

    missing = REQUIRED_FIELDS - metadata.keys()

    if missing:
        raise ValueError(
            f"Missing required metadata: {sorted(missing)}"
        )

    if metadata["status"] not in {
        "draft", "active", "superseded", "retired"
    }:
        raise ValueError("Invalid document status")

    if metadata["access_level"] not in {
        "public", "internal", "restricted"
    }:
        raise ValueError("Invalid access level")

    expected_version_id = (
        f"{metadata['document_id']}-v{metadata['version']}"
    )

    if metadata["version_id"] != expected_version_id:
        raise ValueError("Version ID does not match metadata")


def load_markdown_document(path: Path) -> Document:
    """Read, parse and normalize a Markdown document."""

    text = path.read_text(encoding="utf-8")

    metadata, content = parse_front_matter(text)

    validate_metadata(metadata)

    if not content:
        raise ValueError("Document content cannot be empty")

    return Document(
        id=metadata["version_id"],
        content=content,
        metadata={
            **metadata,
            "source_type": "markdown",
            "source_path": str(path),
        },
    )