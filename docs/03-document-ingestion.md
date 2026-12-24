# Chapter 3: From Markdown Files to Searchable Documents

*Document ingestion and metadata in the Nexora BM25 V1 project*

> We use a fictional company, Nexora Technologies, and a collection of 40 synthetic Markdown documents to learn how a Python retrieval application prepares files for search. If you'd like the motivation first, read [Chapter 1: Understanding RAG](01-rag-fundamentals.md) or [Chapter 2: Designing the Nexora Knowledge Base](02-corpus-design.md).

**Reading path:** [Previous chapter](02-corpus-design.md) · [Documentation index](README.md) · [Next chapter: BM25 Retrieval](04-bm25-retrieval.md)

## What you'll learn

By the end of this chapter, you'll understand:

- Why a folder full of Markdown files is not automatically a searchable corpus.
- The difference between document text, metadata, and a Python document object.
- What YAML front matter is and why parsing must be validated.
- Where lifecycle filtering happens, and why ingestion must prepare for it.
- How to test ingestion separately from BM25 retrieval.
- What the ingestion code checks today, and what it doesn't do yet.

## 1. We have documents. Why can't BM25 search them immediately?

Imagine an employee at Nexora asking:

> What are the current data classification requirements?

We know the answer should come from an applicable company document. Chapter 2 described how Nexora's fictional knowledge base is organized into policies, runbooks, FAQs, architecture decisions, business documents, and technical notes.

But a BM25 ranking algorithm does not automatically understand a directory tree. It needs a collection of searchable text items, each associated with a stable identity. The application must first **read the files**, **separate content from metadata**, and **check that the metadata is valid**, so that a later step can decide which documents are eligible.

That preparation is called **document ingestion**.

Think of it as unpacking a delivery: the files are the packages, the metadata is the shipping label, and the document objects are the organized items ready for the search system. If we mix up a label or include a withdrawn item, even a good ranking algorithm can return the wrong result.

## 2. What exactly is being ingested?

BM25 V1 uses **40 synthetic Nexora Markdown documents** under `data/synthetic/nexora/`, with paths such as:

- `data/synthetic/nexora/policies/SEC-104-v1.0.md`
- `data/synthetic/nexora/policies/SEC-104-v2.0.md`
- `data/synthetic/nexora/runbooks/RUN-301-v1.0.md`
- `data/synthetic/nexora/faqs/FAQ-602-v1.0.md`

Markdown is a convenient source format for an educational project. It is readable in VS Code, works well in Git, and supports headings and structured prose without requiring a complex document-processing service.

Each Nexora file contains two different kinds of information:

1. **Body text**, which describes a policy, process, or decision.
2. **Metadata**, which tells the application how to identify or treat that document.

The filename and folder don't decide anything. The loader reads the identifier and version from the metadata inside the file. If someone renamed `SEC-104-v2.0.md` to `policy.md`, the document would still get the ID `SEC-104-v2.0`.

## 3. What is YAML front matter?

Many Markdown-based systems place structured metadata at the beginning of a file, separated from the body by delimiter lines. This convention is often called **YAML front matter**.

This is the start of `SEC-108-v1.0.md`:

```markdown
---
document_id: SEC-108
version_id: SEC-108-v1.0
title: Data Classification Policy
category: security_policy
owner: Information Security
version: "1.0"
status: active
created_date: "2026-01-10"
effective_date: "2026-02-01"
access_level: internal
supersedes: null
systems:
  - SYS-IDM
  - SYS-AUDIT
tags:
  - classification
  - nexora
---

# Data Classification Policy
```

All 40 files have these 13 keys. The code requires eight of them:

| Key | Required | What the code checks |
|---|---|---|
| `document_id`, `version` | Yes | Together they must form the `version_id` |
| `version_id` | Yes | Must equal `<document_id>-v<version>`; becomes the document's ID |
| `status` | Yes | Must be `draft`, `active`, `superseded`, or `retired` |
| `access_level` | Yes | Must be `public`, `internal`, or `restricted` |
| `title`, `category`, `owner` | Yes | Must be present; the value isn't checked |
| `created_date`, `effective_date`, `supersedes`, `systems`, `tags` | No | Nothing; the values are stored as they are |

Why separate metadata from body text? Because a search query and a lifecycle filter answer different questions:

- **Does the text discuss data classification?** This is about relevance.
- **Is this document version allowed in the search results?** This is about eligibility.

If we treated every metadata value as ordinary searchable prose, terms such as “active” or a version number might influence lexical matching in unintended ways. If we discarded metadata entirely, we could lose the ability to enforce version or lifecycle rules.

In our code, BM25 searches only the body text. One detail weakens that separation: every Nexora body repeats its version and status in a line such as “Version 1.0; status: active.”, so those words are searchable too.

The parser's job is to preserve both kinds of information in a form the rest of the application can use.

## 4. From file to Python document object

Let's follow the path of one file through the code.

**Step 1: Discover the file.** `discover_markdown_files()` finds every `.md` file under the given folder, including subfolders, and sorts the paths.

**Step 2: Read the content.** `load_markdown_document()` reads the file as UTF-8. `parse_front_matter()` splits it at the two `---` lines into metadata and body.

**Step 3: Parse metadata.** `yaml.safe_load()` turns the YAML text into a Python dictionary, and `validate_metadata()` applies the checks from the table above.

**Step 4: Construct a document representation.** The result is a `Document` with three fields: `id` (the `version_id`), `content` (the body text), and `metadata` (all the YAML values, plus `source_type` and `source_path`).

**Step 5: Build the corpus.** `load_corpus()` returns two lists: the documents that loaded, and an `(path, error message)` pair for each file that failed. One broken file doesn't stop the others.

The code is in three modules:

| File | What it does |
|---|---|
| `src/advanced_agentic_rag/ingestion/markdown.py` | Parses and validates one Markdown file |
| `src/advanced_agentic_rag/ingestion/corpus.py` | Finds the files and collects documents and errors |
| `src/advanced_agentic_rag/core/models.py` | Defines the `Document` and `SearchResult` classes |

Why split these responsibilities? A parser should not need to know how BM25 scores a query. A corpus loader should not need to implement YAML syntax itself. Keeping those responsibilities separate makes bugs easier to isolate and tests easier to write.

## 5. What can go wrong during parsing?

It is tempting to think that ingestion is just opening a file and reading its contents. Real ingestion needs to handle mistakes and unexpected input.

We gave the loader a broken file for each of these problems. This is what `load_corpus()` does:

| Problem | Result |
|---|---|
| The file is empty or has no front matter | Rejected: `Missing YAML front matter` |
| The closing `---` is missing | Rejected: `Missing closing YAML delimiter` |
| The YAML has a syntax error | Rejected, with the YAML parser's message |
| A required key is missing | Rejected, for example: `Missing required metadata: ['status']` |
| `status` has an unknown value, such as `Active` with a capital A | Rejected: `Invalid document status` |
| `version_id` doesn't match `document_id` and `version` | Rejected: `Version ID does not match metadata` |
| There is metadata but no body text | Rejected: `Document content cannot be empty` |
| The file is not valid UTF-8 | Rejected, with Python's decoding message |
| Two files have the same `version_id` | **Both load.** `BM25Retriever` then stops with `Duplicate document IDs found` |
| The document is superseded | **Loads normally.** It can be filtered out during the search |

The version check also shows why the version is quoted in the YAML. Without quotes, `version: 1.10` is read as the number 1.1, which no longer matches a `version_id` ending in `v1.10`.

A rejected file is returned in the error list, but `load_corpus()` doesn't raise an exception or print a warning. **The caller must check that list.** Otherwise the document is simply missing, and every question about it looks like a search failure.

A good test isolates one concern at a time. These tests cover ingestion today:

| Test file | What it checks |
|---|---|
| `tests/unit/test_markdown.py` | Valid front matter is parsed, missing front matter and an invalid access level are rejected, and a valid file becomes a `Document` |
| `tests/unit/test_corpus.py` | Files in subfolders are found, a missing folder raises an error, an empty folder gives an empty list, and a broken file doesn't stop the others |
| `tests/Integration/test_nexora_corpus.py` | The Nexora corpus loads as 40 documents with unique IDs and no errors |

Several rejections in the first table have no test of their own yet, including an invalid status, a mismatched `version_id`, and an empty body.

## 6. Where are lifecycle rules applied?

Recall the two versions of the Nexora retention policy:

- `SEC-104-v1.0.md`
- `SEC-104-v2.0.md`

They provide a useful question: **If a user asks about the current policy, should both versions compete in the ranking?**

A purely lexical scorer has no understanding of whether one is superseded. For “What is the current audit-log retention period in SEC-104?”, both versions get exactly the same score. The decision has to come from the metadata.

That separates two concerns:

- **Eligibility:** Which documents are allowed to participate or be returned?
- **Ranking:** Among eligible documents, which best match the query?

In our project, ingestion doesn't filter anything. `load_corpus()` loads every valid document, whatever its status. The filter is in `BM25Retriever.search()`, in this order:

1. Score all indexed documents, including superseded ones.
2. Sort by score. Ties are broken by document ID.
3. Skip documents that share no word with the query.
4. Skip documents whose `status` differs from the requested one, if the caller passed one.
5. Stop after `top_k` accepted results.

This order has three consequences:

- **Filtered documents don't use up places.** With `top_k=5`, the caller still gets five eligible results if there are enough matches.
- **Superseded documents still influence the scores.** They are in the index, so they count when BM25 works out how common a word is.
- **The filter is off by default.** Without a `status`, the tie above is broken by ID, and the outdated `SEC-104-v1.0` comes first.

`tests/unit/test_bm25.py` checks that a search for `active` or `superseded` returns only documents with that status.

There is no separate version rule. The code never compares version numbers, and it doesn't use the `supersedes` key. Someone has to set the old version's `status` to `superseded` by hand.

Also, “newest” and “appropriate” are not always the same thing. A question about the previous rule needs the older version, and the caller can get it with `status="superseded"`.

## 7. How does ingestion affect retrieval quality?

Suppose BM25 fails to return the expected policy. It is natural to look at the BM25 score first. But the problem could have occurred much earlier:

1. The file was never discovered.
2. Its content was parsed incorrectly.
3. Its identifier or metadata was interpreted incorrectly.
4. A filter excluded it.
5. It was eligible but ranked below the top-k cutoff.

Only the fifth case is directly a ranking problem. This is why we test ingestion separately.

For a concrete diagnostic approach, follow the same document through the pipeline:

- Does the source file exist?
- Does the parser return the expected text and metadata?
- Is it in the loader's document list, and not in the error list?
- Does the retriever receive it as a candidate?
- Where does it appear in the ranked results?

This order avoids blaming BM25 for a document that never reached it.

## 8. What we actually completed in BM25 V1

BM25 V1 includes:

- Markdown ingestion that collects errors instead of stopping at the first broken file.
- YAML metadata parsing, with eight required keys and checks on status, access level, and version ID.
- An optional status filter in the search.
- A 40-document synthetic Nexora corpus that loads without errors.
- Automated tests: the full suite has 53 tests, and all of them pass. Run it with `python -m pytest` from the repository root.

It does **not** include:

- Automatic selection of the latest version.
- Access control. `access_level` must have a valid value, but the search ignores it. One document, `BUS-505-v1.0`, is marked `restricted`, and any search can return it.
- A check for duplicate IDs during loading. That error appears only when the search index is built.

## 9. What have we learned?

We began with a folder of Markdown files and a question about Nexora's classification requirements. We now understand why retrieval needs a preparation layer:

- Source files must be discovered and read.
- Body text and metadata serve different purposes.
- Parsed documents need stable identities and consistent representations.
- Ingestion keeps the status, and the search uses it to filter when the caller asks.
- Tests must tell us whether a failure occurred before or during ranking.


## Where we go next

We now have a list of parsed, validated documents. The next question is **how to rank them when a user asks something**.

[Chapter 4: BM25 Retrieval Implementation](04-bm25-retrieval.md) explains lexical matching, tokenization, term frequency, IDF, document length, and the flow from a query to ranked results, based on the code in `retrieval/bm25.py`.

---

**Navigation:** [Previous: Nexora Corpus Design](02-corpus-design.md) · [Documentation index](README.md) · [Next: BM25 Retrieval](04-bm25-retrieval.md)

