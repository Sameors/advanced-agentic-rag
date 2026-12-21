# Chapter 4: How Our BM25 Retriever Finds Documents

*From a question to ranked search results in Python*

>This chapter explains BM25, a lexical search algorithm that ranks documents using words in a query. We use a fictional company, Nexora Technologies, and the actual `BM25Retriever` implementation shared for this project. For background, see [Chapter 1: Why Retrieval Matters](01-rag-fundamentals.md), [Chapter 2: Corpus Design](02-corpus-design.md), or [Chapter 3: Ingestion](03-document-ingestion.md).

**Navigation:** [Previous: Ingestion](03-document-ingestion.md) · [Documentation index](README.md) · [Next: Evaluation](05-retrieval-evaluation.md)

## What you'll learn

- Why a keyword match is only the beginning of relevance ranking.
- How term frequency, inverse document frequency (IDF), and document length shape BM25 scores.
- How our Python retriever builds its index and processes a query.
- What the custom tokenizer does with enterprise identifiers.
- How matching, status filtering, sorting, and top-k selection interact.
- What the shared unit tests verify, and what they do not yet prove.

## 1. A question arrives. Which document should come first?

Imagine a Nexora employee asking:

> What are the operational controls for data classification?

Our synthetic knowledge base contains policies, FAQs, runbooks, and other documents. Several may mention *data*, *classification*, or *controls*. If we returned every file containing any one of those words, the employee would still have to do most of the searching.

So we need more than matching. We need **ranking**: placing the documents that are most likely to help at the top of the list.

Our first implementation uses **BM25**, a lexical retrieval algorithm. “Lexical” means that it works with text tokens and their occurrences, not with an LLM's generated understanding of a question. The output is a list of documents with scores, **not a natural-language answer**.

## 2. Why not simply count matching words?

Suppose a long FAQ repeats “classification” twenty times, while a shorter policy states the relevant rule twice. A naive word-count search might favor the FAQ. But the policy may be the better source.

BM25 balances three ideas:

1. **Term frequency (TF):** A query term appearing in a document is useful, but repeating it many times gives diminishing additional benefit.
2. **Inverse document frequency (IDF):** A rare term can distinguish documents better than a term appearing everywhere.
3. **Document-length normalization:** Long documents should not automatically outrank short ones simply because they contain more words.

For a common Okapi BM25 formulation, a query term's contribution can be expressed as:

`IDF(q) × [f(q,D) × (k1 + 1)] / [f(q,D) + k1 × (1 - b + b × |D| / avgdl)]`

Here `f(q,D)` is the term's frequency in document `D`; `|D|` is document length in tokens; `avgdl` is average corpus document length; and `k1` and `b` control frequency saturation and length normalization. The score sums contributions for query tokens. **The exact IDF definition and handling of common terms depend on the implementation.**

We do not need to memorize the formula to understand its purpose. The practical question is: *Which terms genuinely help us tell relevant documents apart?*

## 3. What our implementation actually uses

The shared source defines `BM25Retriever` in `src/advanced_agentic_rag/retrieval/bm25.py`. It imports `BM25Okapi` from the Python package `rank_bm25`, along with the project's `Document` and `SearchResult` models.

This means we **do not implement the BM25 scoring formula from scratch**. Our class wraps the library with document preparation, query tokenization, filtering, deterministic sorting, and result construction.

That separation is useful for learning: we can focus on the behavior of a retrieval component while using a known BM25 implementation for scoring.

### 3.1 What happens during initialization?

When we create `BM25Retriever(documents)`, the constructor:

1. Starts empty `documents` and `tokenized_corpus` lists.
2. Tokenizes `doc.content` for each input document.
3. Keeps only documents that produce at least one token.
4. Checks retained document IDs for duplicates and raises `ValueError` if any remain duplicated.
5. Raises `ValueError("no valid documents found")` if the input sequence was nonempty but every document was discarded.
6. Builds `BM25Okapi(self.tokenized_corpus)` if any valid documents remain. Otherwise it sets `self.bm25 = None`.

Notice the distinction between an **empty input corpus**, which is accepted, and a **nonempty input with no valid tokenized documents**, which raises an error. Also, duplicate IDs are checked **after** empty-content documents have been excluded.

The documents and token lists are kept in the same order. This matters because the score at index `i` must correspond to `self.documents[i]`.

## 4. How our tokenizer prepares text

Before scoring, BM25 needs tokens. Our `_tokenize` method lowercases the input and combines three regex-based token lists:

- `\b[a-z]{3}-\d{3}\b` for identifiers such as `SEC-104`.
- `\bsys-[a-z]{3,4}\b` for system identifiers such as `SYS-IDM`.
- `\w+` for ordinary word-like sequences.

For example, the shared unit test verifies that:

`SEC-104` becomes `['sec-104', 'sec', '104']`.

Why both forms? The full identifier can help an exact-ID search, while its parts remain available as ordinary tokens. But this is not free: the identifier contributes multiple tokens. That can affect frequencies and scores. The tokenizer also does **not** remove stop words or stem different word forms, so `classification` and `classified` remain distinct tokens.

There is a subtle boundary to note: the identifier regex protects the complete form only when its word boundaries match. The test using `XSEC-1045` checks that a partial embedded string is not extracted as `sec-104`.

### 4.1 Why tokenization is a retrieval decision

A user may type a question in natural language while the document uses a code such as `SEC-104`. If tokenization mishandles the code, even a good ranking formula cannot recover the intended exact match. Conversely, duplicate or overly common tokens may change scoring in unexpected ways.

This is why our earlier SEM-04 investigation examined the actual query token list rather than treating the query as an opaque string.

## 5. From query to scores

The `search` method accepts `query`, `top_k=5`, and an optional `status` string.

Its first checks are straightforward:

- `top_k <= 0` raises `ValueError("top_k must be positive")`.
- If no BM25 index exists, return an empty list.
- Tokenize the query; if it produces no tokens, return an empty list.

Otherwise, the method calls `self.bm25.get_scores(tokens)`. The library produces a score for **each indexed document**, not just documents that will ultimately be returned.

This distinction matters. Scoring is performed against the indexed corpus. The optional status filter does not rebuild the index or recalculate IDF over only matching statuses.

## 6. Ranking, matching, filtering, and top-k

After scoring, our implementation sorts all document indices using two keys:

1. **Descending score**, using `-float(scores[i])`.
2. **Ascending document ID** when scores are equal.

That second key makes equal-score ordering deterministic.

The method then walks the sorted indices and applies additional rules:

**First: Token overlap.** It converts the candidate document's tokens to a set and checks for an intersection with the query tokens. A document with no overlapping token is skipped, even if it has a score value in the library's output.

**Second: Status filtering.** If a `status` argument was supplied, only documents whose `document.metadata.get("status")` equals it are accepted. This is an exact, case-sensitive value comparison as written.

**Third: Result construction.** Each accepted result is a `SearchResult` containing the original `Document`, the numeric BM25 score, and `source="bm25"`.

**Fourth: Top-k cutoff.** The loop stops when the number of accepted results reaches `top_k`. Therefore `top_k` limits the **returned accepted results**, not the number of documents scored.

### 6.1 A negative score can still be returned

Our implementation does not require `score > 0`. It requires token overlap. A matching document can therefore be returned with a negative BM25 score. This is especially relevant to our investigation of common query terms and negative IDF values.

The score is a ranking signal within this index, not a probability that a document is correct or relevant.

### 6.2 What status filtering does not do

The `status` argument filters by metadata value; it does **not** automatically choose the latest version of a policy. If a caller wants “current version only,” the document metadata and calling logic must establish what that means. Version-selection behavior elsewhere in the ingestion pipeline must be documented separately after inspecting that code.

## 7. A practical example: two versions of a policy

The shared tests create a small corpus containing:

- `SEC-104-v1.0`, with text about 90-day audit-log retention and status `superseded`.
- `SEC-104-v2.0`, with text about 180-day retention and status `active`.
- `SEC-105-v1.0`, with an authentication-policy description and status `active`.

The tests search for `Audit logs retention` with a status filter.

This example is useful because it separates two questions:

- **What matches the words?** Both versions share terms about audit logs.
- **What is eligible for this request?** The `status` argument determines which metadata value can be returned.

The retriever does not interpret the 90-day or 180-day policy as a legal or business rule. It simply ranks text and filters metadata. An application or user must still interpret the retrieved content correctly.

## 8. What our unit tests establish

The shared `tests/unit/test_bm25.py` contains 16 test functions. They cover ranking on a small fixture, top-k result count, no-match and empty-query behavior, duplicate IDs, empty corpora, invalid top-k, one-document matching, exclusion of empty documents, identifier tokenization, and status filtering.

The tests give us useful evidence, but we should be precise about what each assertion proves.

| Test area | What is checked | Important limitation |
|---|---|---|
| Ranking | `doc3` ranks first for `Python machine learning` | One small fixture, not all ranking situations |
| Top-k | A search with `top_k=1` returns one result | Does not check every possible filtered case |
| Empty and invalid input | Empty query/corpus and nonpositive `top_k` | Other invalid input types are not covered |
| Identifier tokenization | Complete `SEC-104`, system ID, partial-match rejection | Does not establish ranking quality for all IDs |
| Status filtering | Returned results have requested status | `all(...)` can pass on an empty list |
| Exact identifier ranking | A test named `test_exact_identifier_ranks_first` prints results | **No assertion**, so it does not prove first rank |

Two observations are especially important for honest documentation:

1. `test_exact_identifier_ranks_first` has **no assertions**. It prints result IDs and scores, so pytest can report a pass without verifying the expected order.
2. `test_search_filters_by_status` checks `all(...)` on returned statuses, which also succeeds for an empty result list. The separate superseded-status test is stronger because it explicitly requires the expected older document to appear.

The implementation also has behaviors not explicitly covered by the shared tests: deterministic ID tie-breaking, negative-score returns, status-filtered top-k, and the duplicate-ID rule after empty-document exclusion. These are **coverage gaps**, not proof of defects.

## 9. Why SEM-04 matters to this chapter

In our recorded debugging work, the SEM-04 question concerned operational steps and controls in Nexora's data classification workflow. Several query terms appeared in all 40 documents, including `classification`, `workflow`, `controls`, `operational`, and `data`.

We observed small negative IDF values for these common terms and unexpected FAQ documents at the top of the ranking. The precise IDF behavior is specific to the BM25 implementation and its corpus. We should not claim that every BM25 formula treats common words identically.

The lesson is broader than this one failure: **ranking quality depends on the corpus, tokenizer, scoring formula, and eligibility rules together**. A search method can be correct according to its implementation and still retrieve the wrong document for a user's information need.

We will examine the evidence and competing explanations in [Chapter 6: Debugging BM25](06-bm25-debugging.md), rather than hiding the failure or changing relevance labels to make the baseline look better.

## 10. What have we learned?

We began with a question about Nexora's classification controls and followed it through the retriever:

1. The constructor receives `Document` objects and builds a tokenized corpus.
2. `BM25Okapi` creates the lexical scoring model.
3. A query is tokenized using the same custom method.
4. Scores are calculated for every indexed document.
5. Results are sorted by score and document ID.
6. Token-overlap and optional status rules determine which results are accepted.
7. Up to `top_k` `SearchResult` objects are returned.

This is **retrieval**, not LLM answer generation. The implementation returns evidence candidates that another component could use, but it does not itself produce an answer to the user's policy question.


## Where we go next

We now understand **how** the retriever returns ranked documents. The next question is **how well it works across many questions**.

[Chapter 5: Testing and Retrieval Evaluation](05-retrieval-evaluation.md) will explain golden questions, relevance judgments, Recall@5, Precision@5, and MRR@5, using the recorded BM25 V1 benchmark as a starting point.

---

**Navigation:** [Previous: Document Ingestion](03-document-ingestion.md) · [Documentation index](README.md) · [Next: Retrieval Evaluation](05-retrieval-evaluation.md)


