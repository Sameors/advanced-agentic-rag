# Chapter 3: From Markdown Files to Searchable Documents

*Document ingestion and metadata in the Nexora BM25 V1 project*

> We use a fictional company, Nexora Technologies, and a collection of 40 synthetic Markdown documents to learn how a Python retrieval application prepares files for search. If you'd like the motivation first, read [Chapter 1: Understanding RAG](01-rag-fundamentals.md) or [Chapter 2: Designing the Nexora Knowledge Base](02-corpus-design.md).

**Reading path:** [Previous chapter](02-corpus-design.md) · [Documentation index](README.md) · [Next chapter: BM25 Retrieval](04-bm25-retrieval.md)

## What you'll learn

By the end of this chapter, you'll understand:

- Why a folder full of Markdown files is not automatically a searchable corpus.
- The difference between document text, metadata, and a Python document object.
- What YAML front matter is and why parsing must be validated.
- Why lifecycle and version filtering matter before ranking.
- How to test ingestion separately from BM25 retrieval.
- Which parts of this story are established project milestones and which implementation details still need source-code verification.

## 1. We have documents. Why can't BM25 search them immediately?

Imagine an employee at Nexora asking:

> What are the current data classification requirements?

We know the answer should come from an applicable company document. Chapter 2 described how Nexora's fictional knowledge base is organized into policies, runbooks, FAQs, architecture decisions, business documents, and technical notes.

But a BM25 ranking algorithm does not automatically understand a directory tree. It needs a collection of searchable text items, each associated with a stable identity. The application must first **read the files**, **separate content from metadata**, and **decide which documents are eligible**.

That preparation is called **document ingestion**.

Think of it as unpacking a delivery: the files are the packages, the metadata is the shipping label, and the document objects are the organized items ready for the search system. If we mix up a label or include a withdrawn item, even a good ranking algorithm can return the wrong result.

## 2. What exactly is being ingested?

Our recorded BM25 V1 milestone uses **40 synthetic Nexora Markdown documents** under `data/synthetic/nexora/`. The earlier project inventory contains paths such as:

- `data/synthetic/nexora/policies/SEC-104-v1.0.md`
- `data/synthetic/nexora/policies/SEC-104-v2.0.md`
- `data/synthetic/nexora/runbooks/RUN-301-v1.0.md`
- `data/synthetic/nexora/faqs/FAQ-602-v1.0.md`

Markdown is a convenient source format for an educational project. It is readable in VS Code, works well in Git, and supports headings and structured prose without requiring a complex document-processing service.

A Markdown file may contain two different kinds of information:

1. **Body text**, which describes a policy, process, or decision.
2. **Metadata**, which tells the application how to identify or treat that document.

We should not assume that a filename or folder alone tells the whole story. A file named `SEC-104-v2.0.md` suggests an identifier and version, but the actual ingestion rules must be checked in the Python implementation.

## 3. What is YAML front matter?

Many Markdown-based systems place structured metadata at the beginning of a file, separated from the body by delimiter lines. This convention is often called **YAML front matter**.

For illustration only, a fictional file could carry a document identifier, version, and lifecycle state in its metadata, followed by the document's prose. **This is a conceptual example, not a claim about the exact keys or values in Nexora's current files.**

Why separate metadata from body text? Because a search query and a lifecycle filter answer different questions:

- **Does the text discuss data classification?** This is about relevance.
- **Is this document version allowed in the search results?** This is about eligibility.

If we treated every metadata value as ordinary searchable prose, terms such as “active” or a version number might influence lexical matching in unintended ways. If we discarded metadata entirely, we could lose the ability to enforce version or lifecycle rules.

The parser's job is to preserve both kinds of information in a form the rest of the application can use.

## 4. From file to Python document object

Let's follow the conceptual path of one file.

**Step 1: Discover the file.** The corpus loader finds Markdown files within the selected source directory.

**Step 2: Read the content.** A Markdown parser loads the file and identifies any structured front matter.

**Step 3: Parse metadata.** The YAML content is interpreted as structured values rather than left as a block of raw text.

**Step 4: Construct a document representation.** The application needs a consistent way to keep the document's identity, content, and metadata together.

**Step 5: Build the corpus.** The loader collects the parsed documents so downstream components can operate on them.

These steps describe the responsibilities of an ingestion pipeline. The exact order, class names, method signatures, and exception behavior in our project should be confirmed in the implementation.

The recorded source inventory identifies three especially relevant modules:

| File | What to inspect |
|---|---|
| `src/advanced_agentic_rag/ingestion/markdown.py` | How Markdown and YAML are parsed |
| `src/advanced_agentic_rag/ingestion/corpus.py` | How files are discovered and documents are collected |
| `src/advanced_agentic_rag/core/models.py` | How parsed documents are represented |

Why split these responsibilities? A parser should not need to know how BM25 scores a query. A corpus loader should not need to implement YAML syntax itself. Keeping those responsibilities separate makes bugs easier to isolate and tests easier to write.

## 5. What can go wrong during parsing?

It is tempting to think that ingestion is just opening a file and reading its contents. Real ingestion needs to handle mistakes and unexpected input.

Consider these possible problems:

- A Markdown file is empty.
- The front matter is malformed.
- A required metadata value is missing.
- Two files identify themselves in a conflicting way.
- A version field has an unexpected representation.
- The file cannot be read.
- A document is syntactically valid but should not be included in the active corpus.

These are **test scenarios to consider**, not assertions that the current parser handles each one in a particular way.

A good test isolates one concern at a time. For example, a parser test can check whether a known Markdown sample produces the expected document representation. A corpus-loading test can check which files are included under a specified configuration. A lifecycle test can check that ineligible versions do not leak into the eligible results.

The recorded repository includes `tests/unit/test_markdown.py`, `tests/unit/test_corpus.py`, and `tests/Integration/test_nexora_corpus.py`. Their actual assertions should be used when we document precise behavior.

## 6. Why do lifecycle and version rules belong in ingestion?

Recall the two recorded Nexora files:

- `SEC-104-v1.0.md`
- `SEC-104-v2.0.md`

They provide a useful question: **If a user asks about the current policy, should both versions compete in the ranking?**

A purely lexical scorer might find both highly relevant. It has no inherent understanding of whether one is superseded. That decision comes from the application's document eligibility rules, using metadata and the intended query context.

The BM25 V1 milestone includes lifecycle and version filtering. That is important because it separates two concerns:

- **Eligibility:** Which documents are allowed to participate or be returned?
- **Ranking:** Among eligible documents, which best match the query?

Depending on the design, filtering can happen before ranking or at another controlled stage. The exact order matters for implementation details and must be verified from `corpus.py` and its tests.

Also, “newest” and “appropriate” are not always the same thing. A historical query may legitimately require an older version. The application must define its contract rather than assume one universal rule.

## 7. How does ingestion affect retrieval quality?

Suppose BM25 fails to return the expected policy. It is natural to inspect the BM25 score first. But the problem could have occurred much earlier:

1. The file was never discovered.
2. Its content was parsed incorrectly.
3. Its identifier or metadata was interpreted incorrectly.
4. A filter excluded it.
5. It was eligible but ranked below the top-k cutoff.

Only the fifth case is directly a ranking problem. This is why we test ingestion separately.

For a concrete diagnostic approach, follow the same document through the pipeline:

- Does the source file exist?
- Does the parser return the expected text and metadata?
- Does the corpus loader include it under the intended settings?
- Does the retriever receive it as a candidate?
- Where does it appear in the ranked results?

This order avoids blaming BM25 for a document that never reached it.

## 8. What we actually completed in BM25 V1

The recorded project milestone establishes that we implemented:

- Markdown ingestion.
- YAML metadata parsing.
- Document lifecycle and version filtering.
- A 40-document synthetic Nexora corpus.
- Automated tests as part of a recorded 53-test passing checkpoint.

It does **not**, by itself, tell us every metadata key, every parser exception, or the exact order of filtering operations. Those facts belong in implementation-grounded documentation after inspecting the current source.

This distinction matters for public educational material. We can explain a design pattern using a hypothetical example, but we should never present that example as code or metadata that exists in the repository unless it has been checked.

## 9. What have we learned?

We began with a folder of Markdown files and a question about Nexora's classification requirements. We now understand why retrieval needs a preparation layer:

- Source files must be discovered and read.
- Body text and metadata serve different purposes.
- Parsed documents need stable identities and consistent representations.
- Lifecycle and version rules influence which sources are applicable.
- Tests must tell us whether a failure occurred before or during ranking.

### Check your understanding

1. Why can't BM25 automatically search a directory of Markdown files without preparation?
2. What is the difference between document body text and metadata?
3. Why might a superseded policy score highly even though it should not answer a current-policy question?
4. How would you distinguish a missing document from a poorly ranked document?
5. Which tests would you inspect before changing the BM25 ranking logic?

## Where we go next

We now have a conceptual collection of parsed, eligible documents. The next question is **how to rank them when a user asks something**.

[Chapter 4: BM25 Retrieval Implementation](04-bm25-retrieval.md) will explain lexical matching, tokenization, term frequency, IDF, document length, and the flow from a query to ranked results. That chapter will use the actual `retrieval/bm25.py` implementation as its technical reference.

---

**Navigation:** [Previous: Nexora Corpus Design](02-corpus-design.md) · [Documentation index](README.md) · [Next: BM25 Retrieval](04-bm25-retrieval.md)

