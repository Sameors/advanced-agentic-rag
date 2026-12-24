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

We call that collection a **corpus**. In information retrieval, a corpus is the set of documents the search system can examine. For this project, the BM25 V1 corpus contains **40 synthetic enterprise documents** belonging to a fictional company, Nexora Technologies.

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

The 40 Markdown files are in six folders, and each folder has one `category` value in its metadata:

| Folder | Documents | `category` value | Typical role in the fictional knowledge base |
|---|---:|---|---|
| `architecture/` | 7 | `architecture_decision` | Architecture decision records (`ADR-*`) |
| `business/` | 5 | `business_policy` | Business policies (`BUS-*`) |
| `faqs/` | 5 | `faq` | Frequently asked questions (`FAQ-*`) |
| `policies/` | 6 | `security_policy` | Security policies (`SEC-*`), including two versions of `SEC-104` |
| `runbooks/` | 9 | `runbook` | Operational procedures (`RUN-*`) |
| `technical/` | 8 | `technical_documentation` | Technical documents (`TEC-*`) |
| **Total** | **40** | | |

The integration test in `tests/Integration/test_nexora_corpus.py` checks that all 40 files load without errors and that every document has a unique ID.

Why does this mix matter? A user might ask *what the rule is*, *why it exists*, or *how to follow it*. Those are different information needs. A retriever should not assume that any document containing the same topic words answers all three.

## 4. How we organized the corpus

The documents are in:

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

Suppose a search engine finds two files that both discuss the same security topic. One is an older version, and one is current. If we rank only by words, nothing in the score says which one still applies.

**Metadata** is structured information *about* a document. Every Nexora file starts with the same 13 keys. This is the block from `SEC-104-v2.0.md`:

```yaml
document_id: SEC-104
version_id: SEC-104-v2.0
title: Data Retention Policy
category: security_policy
owner: Information Security
version: "2.0"
status: active
created_date: "2026-01-10"
effective_date: "2026-01-15"
access_level: internal
supersedes: SEC-104-v1.0
systems:
  - SYS-AUDIT
  - SYS-DATA
tags:
  - retention
  - nexora
```

The search can use this information as well as the body text: a caller can ask for documents with one particular `status`.

We should distinguish two questions:

- **Relevance:** Does this document discuss what the user asked?
- **Applicability:** Is this the document version or lifecycle state the application should return?

A document can be relevant but inapplicable. That is why metadata is part of retrieval correctness rather than merely decoration.

**How the code uses the metadata:**

- **Allowed lifecycle values:** `status` must be `draft`, `active`, `superseded`, or `retired`. In the current corpus, 39 documents are `active` and one, `SEC-104-v1.0`, is `superseded`.
- **Default behavior:** `BM25Retriever.search()` has `status=None` by default, so it searches every version. The caller must pass `status="active"` to leave out superseded documents.
- **Filter order:** All loaded documents are scored first. The status filter is then applied to the ranked list, before the `top_k` limit.
- **What is not used yet:** `access_level` is checked for a valid value, but it doesn't restrict who can find a document. `supersedes` is stored, but no code follows it to pick the latest version.

Chapter 3 shows where each of these rules is in the code.

## 6. Why include two versions of the same policy?

The corpus includes both `SEC-104-v1.0.md` and `SEC-104-v2.0.md`. Version 1.0 says audit logs must be kept for 90 days, and version 2.0 says 180 days. Apart from that rule, the two texts differ only in their version and status labels.

This is a useful test case because it separates two concerns that are easy to confuse:

1. Can the system find a document that matches the query?
2. Can it return the appropriate version for the request?

Imagine a question about the currently applicable procedure. For "What is the current audit-log retention period in SEC-104?", both versions get exactly the same BM25 score. The retriever breaks a tie by document ID, so without a filter the **outdated** version comes first. With `status="active"`, only version 2.0 can be returned.

Now imagine a different request: *What did the previous version say?* Here the old document is the right one, and `status="superseded"` returns it. This shows why “always return the newest filename” is not a universal rule. In this project the caller chooses the status; the retriever doesn't work it out from the question.

This chapter explains the design problem. Chapter 3 shows how the Python code parses the metadata and where the filter is applied.

## 7. What makes a corpus useful for testing retrieval?

A realistic retrieval test collection needs more than neatly separated topics.

### 7.1 Some questions should be easy

An exact identifier, such as a known policy ID, can be a strong lexical clue. These cases help verify that the basic retrieval path works.

### 7.2 Some questions should use different wording

A user may ask how long audit logs are *kept*, while the policy says *retained*. The word “kept” doesn't appear in any Nexora document. Lexical methods can miss such matches because they compare tokens rather than understanding every possible paraphrase.

### 7.3 Some documents should overlap

Policies, FAQs, and runbooks may all discuss classification. This forces the ranker to distinguish documents that share vocabulary but differ in purpose.

### 7.4 Some documents should have versions

A superseded version can be a good lexical match but a poor answer to a question about current requirements. That tests filtering as well as scoring.

### 7.5 Relevance labels must be evidence-based

A golden question identifies which documents should count as relevant for evaluation. Changing expected IDs simply to make the benchmark score look better would hide a problem rather than solve it.

The project contains **25 golden evaluation questions** in `evals/golden_questions.json`, five of each type:

| Type | Questions | Expected behavior | Example |
|---|---:|---|---|
| `exact_identifier` | 5 | `retrieve` | What is SEC-108 about? |
| `semantic` | 5 | `retrieve` | How long are audit logs kept under the current policy? |
| `multi_hop` | 5 | `retrieve` | How are access permissions connected to data classification? |
| `ambiguous` | 5 | `clarify` | What is the retention period? |
| `unanswerable` | 5 | `refuse_not_found` | What is Nexora’s office address on Mars? |

Only the **15 `retrieve` questions** have expected documents, so only those are scored.

The benchmark is still a draft. Two of the 15 labels, `EXA-01` and `EXA-02`, are marked as confirmed. The other 13 are marked `pending_corpus_review`, which means nobody has confirmed them yet. [Chapter 5](05-retrieval-evaluation.md) explains what this means for the scores.

## 8. What the BM25 V1 results taught us about corpus design

Our baseline on the 15 scored questions is:

| Metric | BM25 V1 result |
|---|---:|
| Recall@5 | 80.00% |
| Precision@5 | 18.67% |
| MRR@5 | 76.67% |

These numbers describe retrieval against the draft labels. They are not measurements of LLM-generated answers.

A particularly useful failure was **SEM-04**, a question about operational steps and controls in Nexora's data classification workflow. The first five results are all FAQ documents, and the expected document, `SEC-108-v1.0`, is not among them.

During debugging, we found that several query terms, including `classification`, `workflow`, `controls`, `operational`, and `data`, occur in **all 40 documents**. Such words do little to distinguish one document from another.

Our BM25 library, `rank_bm25`, also gives these very common terms a small negative IDF value, about -0.0046. This is **implementation-dependent**, not a universal rule for every BM25 formulation.

What should we conclude? Not that synthetic data is useless, and not that we should rewrite relevance labels to improve the score. Instead, the corpus has taught us something valuable: **repeated enterprise vocabulary can make lexical ranking less discriminative**. A benchmark should expose that limitation honestly.

It also suggests a useful documentation principle. When we describe a failure, show the actual question, expected evidence, returned IDs, and scoring observations. Avoid jumping directly from a disappointing metric to an assumed root cause.

## 9. Experiment: what do five test files hide?

Section 1 claimed that a test on five documents teaches us little. We tested that claim on Nexora, with the retriever unchanged.

**Setup.** We took the five active security policies, `SEC-104-v2.0` to `SEC-108-v1.0`, and the 11 golden questions whose expected documents are all among those five. Then we asked the same 11 questions on all 40 documents. Every search used `status="active"`.

| Measure, same 11 questions | 5 documents | 40 documents |
|---|---:|---:|
| Expected documents in the top 5 (Recall@5) | 100% | 82% |
| The same, with the results shuffled at random | 100% | about 13% |
| An expected document at number 1 | 8 of 11 | 9 of 11 |

### 9.1 The perfect score could not fail

With five documents, the top five always contains every document. Even a random order scores 100%, so the score says nothing about the ranking. On the 40-document corpus, 39 documents are active, and a random order puts the right one in the top five only 5 times in 39, or about 13%. Now a good score means something.

Before running anything, we expected the small set to look clearly better at number 1. It didn't: it was slightly worse, 8 of 11 against 9 of 11. We checked the top-five score only after seeing that result, and that was the score that misled us.

### 9.2 The right document came last

For `SEM-04`, the data classification question, `SEC-108-v1.0` ranks **5th of 5** on the small set and **39th of 39** on the full one. The five-document test still counted it as found.

The cause is a sentence that appears in the review notes of all 40 documents:

> The responsible team checks the source record, confirms its version and classification, and records the resolution.

Because of it, “classification” is in every document and gets a negative weight. `SEC-108-v1.0` uses the word 12 times, more than any other document, so it loses the most.

To test this explanation, we removed the words “and classification” from that sentence, in memory only:

| Corpus | Place of `SEC-108-v1.0` for `SEM-04` |
|---|---:|
| Original | 39 of 39 |
| Two words removed | 1 of 39 |

You can reproduce this from the repository root after installing the project:

```python
from dataclasses import replace
from pathlib import Path

from advanced_agentic_rag.ingestion.corpus import load_corpus
from advanced_agentic_rag.retrieval.bm25 import BM25Retriever

QUESTION = (
    "What operational steps and controls are required "
    "during Nexora's data classification workflow?"
)


def place(documents):
    results = BM25Retriever(documents).search(QUESTION, top_k=99, status="active")
    ids = [result.document.id for result in results]
    return ids.index("SEC-108-v1.0") + 1


documents, errors = load_corpus(Path("data/synthetic/nexora"))
edited = [
    replace(d, content=d.content.replace("version and classification", "version"))
    for d in documents
]
print(place(documents), place(edited))  # 39 1
```

We did not change the corpus files. Deleting words until the score improves would be cheating on our own test, and real companies also copy the same text into many documents.

### 9.3 What this experiment does not prove

- **Last place depends on this BM25 version.** `rank_bm25` can give very common words a negative weight. With a formula that never goes below zero, as in Lucene, the same document ranks 1st of 5 and 5th of 39. That is much better, but four documents about other topics still rank above it.
- **It is one corpus and one failure.** The result shows how a small test can hide a problem. It doesn't measure how often this happens elsewhere.
- **The labels are drafts.** `SEC-108-v1.0` is the expected document for `SEM-04`, but that label is still marked `pending_corpus_review`.

The practical lesson is to check whether a test can fail. Shuffle the results and score them again. If the score stays high, the test is too easy.

## 10. What we have established before ingestion

We began with a question about Nexora's data classification requirements. To answer it reliably, we need a searchable collection that contains relevant source material and enough metadata to distinguish applicable documents.

Our synthetic corpus gives us:

- Different document types with overlapping information needs.
- Stable identifiers that tests and examples can reference.
- A versioned-policy case for lifecycle behavior.
- A repeatable collection for lexical ranking experiments.
- Known challenges, including repetitive vocabulary, that make evaluation meaningful.

The next question is practical: **How does a Python application turn these Markdown files and their metadata into objects that a retriever can use?**

That is the subject of **[Chapter 3: Document Ingestion and Metadata](03-document-ingestion.md)**. We will follow the path from a source file to a parsed document, then see where the lifecycle filter is applied.

---

**Chapter navigation:** [Previous: RAG Fundamentals](01-rag-fundamentals.md) · [Documentation index](README.md) · [Next: Document Ingestion](03-document-ingestion.md)


