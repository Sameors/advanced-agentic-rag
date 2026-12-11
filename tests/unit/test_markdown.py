import pytest

from advanced_agentic_rag.ingestion.markdown import (
    parse_front_matter,
    validate_metadata,
    load_markdown_document,
)


def test_parse_front_matter():
    text = """---
document_id: SEC-104
version_id: SEC-104-v2.0
---
# Data Retention Policy
Audit logs are retained for 180 days.
"""

    metadata, content = parse_front_matter(text)

    assert metadata["document_id"] == "SEC-104"
    assert "180 days" in content


def test_missing_front_matter():
    with pytest.raises(ValueError):
        parse_front_matter("# Document without metadata")


def test_invalid_access_level():
    metadata = {
        "document_id": "SEC-104",
        "version_id": "SEC-104-v2.0",
        "title": "Data Retention Policy",
        "category": "security_policy",
        "owner": "Information Security",
        "version": "2.0",
        "status": "active",
        "access_level": "secret",
    }

    with pytest.raises(ValueError):
        validate_metadata(metadata)


def test_load_markdown_document(tmp_path):
    path = tmp_path / "SEC-104-v2.0.md"

    path.write_text(
        """---
document_id: SEC-104
version_id: SEC-104-v2.0
title: Data Retention Policy
category: security_policy
owner: Information Security
version: "2.0"
status: active
access_level: internal
---
# Data Retention Policy

Audit logs are retained for 180 days.
""",
        encoding="utf-8",
    )

    document = load_markdown_document(path)

    assert document.id == "SEC-104-v2.0"
    assert document.metadata["access_level"] == "internal"
    assert "180 days" in document.content