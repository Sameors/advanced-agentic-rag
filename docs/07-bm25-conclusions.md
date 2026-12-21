# Chapter 7: BM25 V1 Conclusions

**Previous:** [Chapter 6: Debugging BM25 Retrieval](06-bm25-debugging-draft.md)  
**Documentation index:** [Documentation home](README.md)

## 1. Why close a first version deliberately?

A first working retriever is not the end of a retrieval project. It is the first point at which we can ask useful, evidence-based questions: What did we implement? Which behaviors did we test? What did our benchmark measure? Where did the system struggle, and what do we actually know about those struggles?

In this project, we built an initial keyword retrieval pipeline for **Nexora Technologies**, a fictional enterprise with a synthetic knowledge base. BM25 V1 gives us a concrete baseline for later comparisons. We should preserve its behavior and measurements rather than retroactively improving its scores by changing labels or quietly changing the algorithm.

This chapter closes that first iteration. It is a record of engineering decisions and limitations, not a claim that the search problem is solved.

## 2. What we built

The Nexora corpus contains **40 Markdown documents**, including policies, architecture decisions, runbooks, technical materials, business documents, and FAQs. The ingestion layer reads Markdown and metadata, while the retriever operates on the resulting `Document` objects.

The `BM25Retriever` implementation:

1. Accepts a sequence of `Document` objects.
2. Lowercases and tokenizes each document's `content`.
3. Retains complete identifiers such as `sec-104` and `sys-idm` alongside ordinary word tokens.
4. Excludes documents whose content produces no tokens.
5. Rejects duplicate IDs among retained documents.
6. Builds an index with `rank_bm25.BM25Okapi`.
7. Scores a tokenized query against the indexed corpus.
8. Sorts by descending score, breaking ties by document ID.
9. Excludes documents with no overlapping query tokens and optionally filters by exact metadata status.
10. Returns up to `top_k` `SearchResult` objects containing a document, score, and `source="bm25"`.

The status filter is applied **after scoring**, not by rebuilding an index over only active or superseded documents. That distinction matters when interpreting scores and ranking.

The implementation is deliberately small. It is easy to inspect and offers a good starting point for learning how lexical retrieval behaves.

## 3. What our tests establish

The shared `test_bm25.py` has **16 test functions** covering relevant ranking, Top-K limits, empty queries, no-match searches, duplicate IDs, empty documents, identifier tokenization, and status filtering.

These tests provide evidence that the intended control flow has been considered. They are not the same as proving retrieval quality on real questions.

Two coverage boundaries are especially useful lessons:

- `test_exact_identifier_ranks_first` prints results but does **not assert** which document ranks first. Its name promises more than its current assertions establish.
- An assertion such as `all(result.document.metadata["status"] == "active" for result in results)` also passes for an empty result list. A test of useful retrieval should assert the expected document is present when appropriate.

The source was reviewed for this documentation, but the complete test suite was **not rerun during this review**. A previously recorded project checkpoint reported **53 passing tests**; that is historical context, not a fresh verification result.

## 4. How we evaluated retrieval quality

Our draft benchmark, `nexora-retrieval-v0.1`, contains **25 questions**, divided evenly into five categories:

| Category | Count | Expected behavior |
|---|---:|---|
| Exact identifier (EXA) | 5 | Retrieve |
| Semantic wording (SEM) | 5 | Retrieve |
| Multi-hop (MUL) | 5 | Retrieve |
| Ambiguous (AMB) | 5 | Clarify |
| Unanswerable (UNA) | 5 | Refuse / not found |

The current evaluation runner selects only `expected_behavior == "retrieve"`. Consequently, the recorded BM25 scores concern **15 retrieval questions**, not the ambiguous and unanswerable cases.

For each selected question, the runner retrieves at K=5, compares returned document-version IDs against `expected_version_ids`, and calculates:

- **Recall@5:** Fraction of expected relevant document IDs found in the first five results.
- **Precision@5:** Number of distinct expected IDs found in the first five, divided by five.
- **Reciprocal Rank@5:** `1 / rank` of the first expected document, or zero if none appears.

The aggregate report averages each metric equally across questions. It is a macro-average, not a measure of answer correctness or business impact.

## 5. Our recorded BM25 V1 baseline

| Measure | Recorded result | Scope |
|---|---:|---|
| Recall@5 | **80.00%** | 15 retrieval questions |
| Precision@5 | **18.67%** | 15 retrieval questions |
| Mean Reciprocal Rank@5 | **76.67%** | 15 retrieval questions |

These are **provisional historical measurements**. They should not be presented as independently verified performance on the complete Nexora corpus.

A low Precision@5 does not automatically mean the first result is bad. Many questions have only one expected document. If BM25 retrieves that one document and four other documents, Precision@5 is 1/5, or 20%, even when the expected document ranks first. The metric must be read together with recall, reciprocal rank, and the number of labeled relevant documents.

Likewise, strong aggregate values can conceal individual failures. A single difficult question can reveal more about the retriever than the overall average.

## 6. The SEM-04 case: what we learned

One benchmark question asks:

> What operational steps and controls are required during Nexora's data classification workflow?

Its draft expected document is `SEC-108-v1.0`. In the recorded run, the top five results were `FAQ-602-v1.0`, `FAQ-601-v1.0`, `FAQ-604-v1.0`, `FAQ-603-v1.0`, and `FAQ-605-v1.0`. The expected document did not appear in the top five, so this question received zero for all three metrics.

Our debugging recorded that the terms `classification`, `workflow`, `controls`, `operational`, and `data` each occurred in all **40** indexed documents. Their observed inverse document frequency was approximately **-0.004603**. We also inspected these BM25 scores:

| Document | Recorded score |
|---|---:|
| `FAQ-602-v1.0` | -0.061796 |
| `SEC-108-v1.0` | -0.076766 |

Because -0.061796 is greater than -0.076766, the FAQ could rank above the policy even though both scores were negative. The retriever does not require a positive score; it requires token overlap before admitting a result.

This investigation demonstrates that **shared vocabulary, tokenization, corpus statistics, and document-length normalization can produce unintuitive lexical rankings**. It does not prove that one factor alone caused SEM-04, nor that `SEC-108-v1.0` is the only correct relevant document. That relevance judgment still requires reading the source documents.

For the detailed walkthrough, see [Chapter 6](06-bm25-debugging-draft.md).

## 7. What the benchmark does not yet prove

The golden dataset identifies itself as `0.1-draft`. Only **EXA-01** and **EXA-02** are marked `confirmed_from_prior_test_fixture`; the other **13 retrieval questions** are marked `pending_corpus_review`.

This is not a minor footnote. An evaluation score is meaningful only if its expected documents are defensible.

Our validation layers do different jobs:

- `load_golden_questions()` parses JSON and rejects missing or duplicate question IDs.
- `check_benchmark_readiness()` flags retrieval questions without expected IDs.
- `validate_benchmark()` can check whether expected IDs exist and whether their status matches the requested filter, **if the calling workflow invokes it**.
- None of these functions reads a document and determines whether its contents truly answer a question.

The runner calls the readiness check, but does **not** directly call `validate_benchmark()`. We must not describe full corpus or semantic validation as automatic.

Before promoting the baseline to a validated benchmark, review the 40 Markdown documents and annotate evidence for each expected ID. For multi-hop questions, check whether all required documents are labeled and whether alternative valid documents are missing. Preserve a record of label changes and why they were justified.

## 8. What BM25 V1 does well, and where it stops

**Strengths of this version**

- Simple, inspectable keyword retrieval with a widely used BM25 implementation.
- Explicit support for enterprise-style identifiers in query and document tokenization.
- Deterministic tie-breaking and configurable Top-K selection.
- Exact status filtering to distinguish active and superseded material.
- Unit tests and an evaluation pipeline that make behavior measurable.

**Current boundaries**

- Lexical overlap is not the same as semantic relevance. Related terms with different word forms may not match as intended.
- The custom tokenizer can emit both a complete identifier and its components, changing token frequencies.
- BM25 uses the full indexed corpus for its statistics even when a status filter is supplied at search time.
- Negative scores and widely shared vocabulary can make rankings surprising.
- There is no demonstrated answer generation, multi-step reasoning, clarification behavior, or refusal evaluation in this BM25 runner.
- The draft relevance labels and corpus-absence judgments are not yet independently established.

These are useful boundaries for a first baseline, not reasons to discard the work.

## 9. What a responsible closure looks like

We can call BM25 V1 **implemented and documented**, while keeping benchmark verification as an explicit open item.

Before using the numbers as a comparison point for another retriever, we should:

1. Freeze the exact code, corpus snapshot, benchmark version, and K value used for the baseline.
2. Run the unit tests and record the command and outcome.
3. Validate expected IDs and status metadata against the same corpus snapshot.
4. Inspect document evidence and correct relevance labels only where justified.
5. Rerun the evaluation and preserve both the original provisional report and the validated result.
6. Investigate failures by question type rather than relying only on aggregate scores.

The next retrieval approach may use dense embeddings, hybrid ranking, or other techniques. Those are **candidates for future experiments**, not fixes already demonstrated here. A fair comparison must use the same verified benchmark and disclose any changed corpus, filters, or evaluation rules.

## 10. Final takeaway

BM25 V1 gave us more than a search function. It gave us a repeatable way to turn Markdown documents into a searchable collection, measure retrieval against labeled questions, and investigate a real failure at the level of tokens, document frequency, scores, and ranking.

The most important lesson is methodological: **separate what the code does, what the tests establish, what the benchmark reports, and what the document evidence actually supports.** That separation makes the next iteration credible.

---

**Previous:** [Chapter 6: Debugging BM25 Retrieval](06-bm25-debugging-draft.md)  
**Back to:** [Documentation index](README.md)
