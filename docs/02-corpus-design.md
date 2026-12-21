# Chapter 2: Designing the Nexora Enterprise Knowledge Base

This chapter explains how we designed a fictional collection of enterprise documents for a Python search system. A **corpus** is simply the collection of documents being searched; **BM25** is the ranking method used to find likely matches. If you want to understand why retrieval matters in the first place, start with [Chapter 1: Understanding RAG and Why Retrieval Matters](01-rag-fundamentals.md).

## What you'll learn

Imagine an employee at **Nexora Technologies**, our fictional company, asking an AI assistant for the current data classification rules. A language model might explain data classification in general, but it cannot safely assume it knows Nexora's actual policy. The application first needs to find a relevant document. This process is called **information retrieval**.

[Chapter 1](01-rag-fundamentals.md) explains the motivation for retrieval and how it connects to a language model. Here, we focus on the documents that make retrieval possible.

Now we face a more basic question: **what should that retriever search?**

By the end of this chapter, you'll understand why we built a synthetic enterprise corpus, how different document types create realistic search problems, why versions and metadata matter, and how corpus design affects BM25 evaluation.

## 1. A search engine needs something worth searching

Imagine building a search engine and testing it against five nearly identical documents. Every query contains the exact title of its target document. The engine returns the expected file each time. It looks successful.

But what have we learned? Not much about how it behaves when a real user asks a vague question, when two documents discuss the same subject, or when an old policy resembles a current one.

This is why our first task was not simply to write a BM25 class. We needed a collection of documents that could expose retrieval strengths and weaknesses.

We call that collection a **corpus**. In information retrieval, a corpus is the set of documents the search system can examine. For this project, the recorded BM25 V1 corpus contains **40 synthetic enterprise documents** belonging to a fictional company, Nexora Technologies.

A corpus is not just sample data. It shapes what “relevant” means, what vocabulary the search engine encounters, and which mistakes we can detect.

## 2. Why invent Nexora instead of using real company documents?

We wanted examples that feel like workplace information without publishing actual internal company material. A fictional enterprise lets us create policies, runbooks, architecture decisions, FAQs, and business documents in a controlled setting.

That gives us three advantages:

1. **Safe sharing.** Developers can inspect the corpus and reproduce exercises without needing access to an employer's internal files.
2. **Controlled experiments.** We can deliberately include related topics, overlapping terminology, and document versions to test retrieval behavior.
3. **Repeatable evaluation.** The same corpus can be used for a defined set of questions, expected documents, and regression tests.

There is also a limitation. Synthetic documents can sound more uniform than real enterprise writing. When many documents reuse the same vocabulary, lexical retrieval can struggle to distinguish them. We observed this problem during BM25 V1 debugging.

So Nexora is not intended to be a perfect simulation of an enterprise. It is a **learning environment with measurable behavior**.

## 3. Why have different kinds of documents?

Return to the employee's question:

> What are Nexora's current data classification requirements?

Where should the answer live? A security policy might define the requirement. A runbook might describe the steps for carrying it out. An FAQ might provide a shorter explanation. An architecture decision might describe why a system follows a related design.

These sources can all contain the same words but serve different purposes. That is exactly what makes retrieval interesting.

The recorded repository inventory places the 40 Markdown files in six groups:

| Folder | Documents in recorded inventory | Typical role in the fictional knowledge base |
|---|---:|---|
| `architecture/` | 7 | Architecture decision records (`ADR-*`) |
| `business/` | 5 | Business-oriented information (`BUS-*`) |
| `faqs/` | 5 | Frequently asked questions (`FAQ-*`) |
| `policies/` | 6 | Security and policy material (`SEC-*`), including two versions of one ID |
| `runbooks/` | 9 | Operational procedures (`RUN-*`) |
| `technical/` | 8 | Technical documents (`TEC-*`) |
| **Total** | **40** | |

These counts come from the earlier recorded file inventory, not a fresh scan of the current repository. The filenames are useful anchors; their precise contents must be checked before we quote them as evidence.

Why does this mix matter? A user might ask *what the rule is*, *why it exists*, or *how to follow it*. Those are different information needs. A retriever should not assume that any document containing the same topic words answers all three.

## 4. How we organized the corpus

The recorded project path is:

`data/synthetic/nexora/`

Under it, the six folders group documents by their purpose. The names also use recognizable identifiers and versions, for example:

- `policies/SEC-104-v1.0.md`
- `policies/SEC-104-v2.0.md`
- `architecture/ADR-201-v1.0.md`
- `runbooks/RUN-301-v1.0.md`
- `faqs/FAQ-602-v1.0.md`

These filenames are more useful than names such as `document1.md`. They let a reader and a test refer to the same source unambiguously.

But a filename alone is not enough. The retrieval application also needs to interpret the document's content and metadata. That is where Markdown ingestion and YAML parsing enter the picture.

## 5. Why metadata matters as much as text

Suppose a search engine finds two files that both discuss the same security topic. One is an older version, and one is current. If we rank only by words, the older file could score higher simply because it repeats the query terms more often.

**Metadata** is structured information *about* a document. Depending on the schema, it might describe an identifier, version, lifecycle state, document type, or other properties.

Our BM25 V1 milestone includes **YAML metadata parsing** and **document lifecycle/version filtering**. That means the system is not limited to raw body text when determining which documents are eligible.

We should distinguish two questions:

- **Relevance:** Does this document discuss what the user asked?
- **Applicability:** Is this the document version or lifecycle state the application should return?

A document can be relevant but inapplicable. That is why metadata is part of retrieval correctness rather than merely decoration.

**Implementation checkpoint:** The exact YAML keys, allowed lifecycle values, default behavior, and filter order must be read from `src/advanced_agentic_rag/ingestion/markdown.py`, `src/advanced_agentic_rag/ingestion/corpus.py`, and the document front matter. We will not invent a sample schema and present it as the actual one.

## 6. Why include two versions of the same policy?

The recorded inventory includes both `SEC-104-v1.0.md` and `SEC-104-v2.0.md`.

This is a useful test case because it separates two concerns that are easy to confuse:

1. Can the system find a document that matches the query?
2. Can it return the appropriate version for the request?

Imagine a question about the currently applicable procedure. Both versions may share most of their vocabulary. A lexical scorer may rank either one highly. The lifecycle/version rules must determine whether an older version is eligible for that question.

Now imagine a different request: *What did the previous version say?* Depending on the application and its filters, historical retrieval may be legitimate. This shows why “always return the newest filename” is not a universal rule. The correct behavior depends on the query and the implemented eligibility contract.

This chapter explains the design problem. Chapter 3 will inspect how the Python code actually parses and applies those rules.

## 7. What makes a corpus useful for testing retrieval?

A realistic retrieval test collection needs more than neatly separated topics.

### 7.1 Some questions should be easy

An exact identifier, such as a known policy ID, can be a strong lexical clue. These cases help verify that the basic retrieval path works.

### 7.2 Some questions should use different wording

A user may ask for *required operational steps*, while the relevant document uses different phrasing. Lexical methods can miss such matches because they compare tokens rather than understanding every possible paraphrase.

### 7.3 Some documents should overlap

Policies, FAQs, and runbooks may all discuss classification. This forces the ranker to distinguish documents that share vocabulary but differ in purpose.

### 7.4 Some documents should have versions

A superseded version can be a good lexical match but a poor answer to a question about current requirements. That tests filtering as well as scoring.

### 7.5 Relevance labels must be evidence-based

A golden question identifies which documents should count as relevant for evaluation. We must verify those judgments against the corpus. Changing expected IDs simply to make the benchmark score look better would hide a problem rather than solve it.

The recorded project contains **25 golden evaluation questions** in `evals/golden_questions.json`. Their categories and relevance labels should be inspected directly before documenting precise distributions or examples.

## 8. What the BM25 V1 results taught us about corpus design

Our recorded baseline was:

| Metric | Recorded BM25 V1 result |
|---|---:|
| Recall@5 | 80.00% |
| Precision@5 | 18.67% |
| MRR@5 | 76.67% |

These numbers describe retrieval against a recorded evaluation set. They are not measurements of LLM-generated answers.

A particularly useful failure was **SEM-04**, a question about operational steps and controls in Nexora's data classification workflow. In the observed run, the first five results were FAQ documents, while the expected relevant material was absent from the top five.

During debugging, we found that several query terms, including `classification`, `workflow`, `controls`, `operational`, and `data`, occurred in **all 40 documents** in the recorded analysis. Such words do little to distinguish one document from another.

The observed BM25 implementation also produced small negative IDF values for these very common terms. This is **implementation-dependent**, not a universal rule for every BM25 formulation.

What should we conclude? Not that synthetic data is useless, and not that we should rewrite relevance labels to improve the score. Instead, the corpus has taught us something valuable: **repeated enterprise vocabulary can make lexical ranking less discriminative**. A benchmark should expose that limitation honestly.

It also suggests a useful documentation principle. When we describe a failure, show the actual question, expected evidence, returned IDs, and scoring observations. Avoid jumping directly from a disappointing metric to an assumed root cause.

## 9. What we have established before ingestion

We began with a question about Nexora's data classification requirements. To answer it reliably, we need a searchable collection that contains relevant source material and enough metadata to distinguish applicable documents.

Our synthetic corpus gives us:

- Different document types with overlapping information needs.
- Stable identifiers that tests and examples can reference.
- A versioned-policy case for lifecycle behavior.
- A repeatable collection for lexical ranking experiments.
- Known challenges, including repetitive vocabulary, that make evaluation meaningful.

The next question is practical: **How does a Python application turn these Markdown files and their metadata into objects that a retriever can use?**

That is the subject of **[Chapter 3: Document Ingestion and Metadata](03-document-ingestion.md)**. We will follow the path from a source file to a parsed document, then examine how lifecycle and version rules affect the corpus presented to BM25.

---

**Chapter navigation:** [Previous: RAG Fundamentals](01-rag-fundamentals.md) · [Documentation index](README.md) · [Next: Document Ingestion](03-document-ingestion.md)


