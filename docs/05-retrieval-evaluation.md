# Chapter 5: How Do We Know Our Retriever Works?

*Testing, golden questions, and the provisional BM25 V1 evaluation*

> We use a fictional company, Nexora Technologies, and a BM25 search system built over 40 synthetic Markdown documents. BM25 returns ranked documents, not LLM-generated answers. Here we ask whether those returned documents are relevant. For background, see [Chapter 1: Why Retrieval Matters](01-rag-fundamentals.md) or [Chapter 4: Our BM25 Retriever](04-bm25-retrieval.md).

**Navigation:** [Previous: BM25 Implementation](04-bm25-retrieval.md) · [Documentation index](README.md) · [Next: Debugging](06-bm25-debugging.md)

## What you'll learn

By the end, you'll understand why passing unit tests is not the same as finding the right information, how golden questions define an evaluation task, what Recall@5, Precision@5, and MRR@5 measure, how our Python evaluation pipeline works, and why our current benchmark must be described as **provisional**.

## 1. Our code runs. Is the search actually good?

Imagine a Nexora employee asking:

> What are the current audit-log retention requirements?

Our BM25 retriever runs without an exception and returns five documents. That's encouraging, but it doesn't tell us whether any of those documents contains the answer.

We can test whether the retriever handles an empty query, rejects duplicate IDs, and returns at most five results. Those are **software behavior tests**. They tell us whether the component follows its contract.

A different question is: **Did it find the evidence the user needed?** That is a **retrieval quality** question. We need examples of information needs, documents judged relevant to each one, and a way to compare the ranked results against those judgments.

That is why we built a golden-question benchmark.

## 2. What is a golden question?

A **golden question** is a test question paired with expected behavior and, when appropriate, one or more document IDs judged relevant. The expected IDs are often called *relevance labels* or *ground truth*.

For example, our benchmark includes:

- `EXA-01`: “What is the current audit-log retention period in SEC-104?” Expected ID: `SEC-104-v2.0`; status filter: `active`.
- `EXA-02`: “What did SEC-104 previously require for audit-log retention?” Expected ID: `SEC-104-v1.0`; status filter: `superseded`.

These two questions show why a good benchmark should distinguish the *current* version from a historical version. A search that always returns the newest policy would fail the second information need.

But an expected ID written in JSON is not automatically true. It must be checked against the actual document. Otherwise we may measure agreement with a mistaken label rather than genuine retrieval quality.

## 3. What is in our benchmark?

The supplied `evals/golden_questions.json` identifies itself as:

- Benchmark ID: `nexora-retrieval-v0.1`
- Version: `0.1-draft`
- Corpus: `data/synthetic/nexora`
- Total questions: **25**

The questions are grouped into five categories, each containing five questions:

| Category | Purpose | `expected_behavior` | Evaluated by the current retrieval runner? |
|---|---|---|---|
| Exact identifier (`EXA`) | Search with a document code or precise identifier | `retrieve` | Yes |
| Semantic wording (`SEM`) | Search using more natural or paraphrased wording | `retrieve` | Yes |
| Multi-hop (`MUL`) | Questions that may need information from multiple documents | `retrieve` | Yes |
| Ambiguous (`AMB`) | Questions needing clarification | `clarify` | No |
| Unanswerable (`UNA`) | Questions expected to lack an answer in the corpus | `refuse_not_found` | No |

**Important:** The runner evaluates **15 retrieval questions**, not all 25. It selects only records with `expected_behavior == "retrieve"`. The ambiguous and unanswerable questions are present in the dataset but are not evaluated by the current BM25 retrieval runner.

This is not an accidental omission. A lexical retriever returns documents; it does not implement an assistant's clarification or refusal behavior. Those behaviors need a different evaluation design.

## 4. What happens before scoring?

The pipeline begins with `load_golden_questions(path)` in `evaluation/golden_loader.py`. It reads the JSON file as UTF-8, extracts `data["questions"]`, and rejects missing or duplicate `question_id` values.

That check is useful, but it is deliberately narrow. It does not prove that question text, expected IDs, or relevance labels are correct.

Next, the runner uses `select_retrieval_questions()` to keep only questions marked for retrieval. Then `check_benchmark_readiness()` rejects retrieval questions whose `expected_version_ids` are empty or missing.

There is a **separate** `validate_benchmark(questions, documents)` function. It can verify that expected IDs exist in the supplied document collection and, when a nonempty status filter is present, that expected documents have matching metadata status.

The distinction matters: **the shared runner calls the readiness check, but does not itself call `validate_benchmark()`**. We must not describe full corpus consistency validation as automatic unless the calling workflow separately invokes it.

Even when both validators pass, they do not inspect whether a document actually answers the question. That requires evidence review.

## 5. How one question is evaluated

The runner's `evaluate_question()` reads four fields from a question:

1. `question`: the query text.
2. `expected_version_ids`: the document IDs labeled relevant.
3. `status_filter`: the metadata status to pass to the retriever.
4. `question_id`: the identifier used to report the result.

It calls `retriever.search(query=query, top_k=k, status=status)`, converts the returned `SearchResult` objects into document IDs, and computes three metrics. Its output records the question ID, retrieved IDs, Recall@K, Precision@K, and Reciprocal Rank@K.

This is a **document-ID comparison**, not a comparison of generated answer text. `SEC-104-v1.0` and `SEC-104-v2.0` count as different IDs.

## 6. Recall@5: Did we find the relevant documents?

Suppose a question has two expected relevant documents, `SEC-104-v2.0` and `SEC-106-v1.0`. If both appear in the first five results, Recall@5 is **2/2 = 100%**. If only one appears, Recall@5 is **1/2 = 50%**.

Our `recall_at_k()` function takes the set of expected IDs and the set of the first `k` retrieved IDs. It divides the number of IDs in their intersection by the number of unique expected IDs.

This metric answers: *Of the relevant documents we expected, how many did the retriever recover?*

It does **not** say whether the irrelevant results are distracting or whether an LLM would answer correctly. It also depends on whether the expected set is complete and accurate.

The function rejects nonpositive `k` and an empty expected-ID list.

## 7. Precision@5: How much of the result list is relevant?

Now suppose the retriever returns five documents, but only one is labeled relevant. Precision@5 is **1/5 = 20%**.

Our `precision_at_k()` function uses a **fixed denominator of `k`**, even when fewer than `k` results are returned. Thus, one relevant result returned with `k=5` gives 20% precision, not 100%.

This is an important reason why a query can have **Recall@5 = 100%** and **Precision@5 = 20%** at the same time: it recovered its only expected document, but the five result slots contained four other documents.

As with recall, the implementation compares sets of IDs. This is appropriate for our unique-document results, but it means duplicate IDs in a hypothetical result list would not be counted multiple times.

## 8. Reciprocal Rank and MRR@5: How early was the first good result?

Users often look at the first result before anything else. **Reciprocal Rank (RR)** captures the position of the first relevant document:

| First relevant result | Reciprocal Rank |
|---|---:|
| Rank 1 | 1.0 |
| Rank 2 | 0.5 |
| Rank 3 | 0.333... |
| Rank 5 | 0.2 |
| No relevant result in top five | 0.0 |

Our `reciprocal_rank_at_k()` walks the top `k` retrieved IDs in order and returns `1/rank` at the first relevant ID. If none is found, it returns zero.

**Mean Reciprocal Rank (MRR)** averages these values across evaluated questions. The runner's aggregation function calculates this mean directly from each question's `reciprocal_rank_at_k` value. Although `mean_reciprocal_rank()` is imported from `metrics.py`, the runner does not call that helper.

MRR rewards placing *at least one* relevant document early. It does not tell us whether all relevant documents were retrieved, so it complements rather than replaces recall.

## 9. What did BM25 V1 achieve?

The recorded baseline for the **15 retrieval questions** was:

| Metric | Recorded result |
|---|---:|
| Recall@5 | **80.00%** |
| Precision@5 | **18.67%** |
| MRR@5 | **76.67%** |

The runner aggregates by taking the arithmetic mean of each metric across evaluated questions. Every question receives equal weight, even when the number of expected relevant documents differs. This is a **macro-average**.

These results are useful as a recorded starting point, but **they are provisional**. The dataset explicitly labels itself `0.1-draft`. Only `EXA-01` and `EXA-02` are marked `confirmed_from_prior_test_fixture`; the other **13 retrieval questions** are marked `pending_corpus_review`.

That means we should not present the figures as independently validated retrieval accuracy. We can accurately call them the **recorded BM25 V1 baseline against draft relevance labels**.

## 10. What do failures tell us?

One recorded example is `SEM-04`:

> What operational steps and controls are required during Nexora's data classification workflow?

The draft label expects `SEC-108-v1.0`. In the recorded run, the top five were `FAQ-602-v1.0`, `FAQ-601-v1.0`, `FAQ-604-v1.0`, `FAQ-603-v1.0`, and `FAQ-605-v1.0`. The calculated Recall@5, Precision@5, and Reciprocal Rank@5 were all zero.

This tells us something precise: **the document labeled relevant was absent from the top five**. It does not, by itself, prove that the label is correct or that negative IDF was the sole cause.

We investigated tokenization, repetitive vocabulary, document frequencies, and BM25 scores. Those findings are valuable, but they belong in a careful debugging account that separates observation from explanation.

Another recorded failure was `MUL-01`, which also had zero values at the top-five cutoff. Multi-hop questions are particularly useful because a single highly ranked document may not cover every part of the information need.

## 11. Why ground truth matters more than a good-looking score

Suppose we discover that a document we labeled relevant does not actually contain the answer. We have two problems to distinguish:

- **Retriever problem:** The label is valid, but the document was missed.
- **Benchmark problem:** The label was incorrect or incomplete.

Changing labels solely to improve metrics is not legitimate. But correcting labels after examining actual document evidence is necessary for a trustworthy benchmark.

Our draft's `ground_truth_note` explicitly warns that labels beyond the SEC-104 fixture cases need review. It also says that empty expected IDs for ambiguous or unanswerable questions must not automatically be interpreted as proof that the corpus contains no answer.

Before publishing final claims about retrieval quality, we should inspect the corresponding Markdown sources, confirm which document passages support each question, and record any justified label corrections separately from retrieval-code changes.

## 12. What have we learned?

We began with a working BM25 retriever and asked whether its results were useful. We learned to separate three kinds of confidence:

1. **Unit-test confidence:** The code behaves as tested.
2. **Benchmark-structure confidence:** Question records and expected IDs meet validation rules.
3. **Retrieval-quality confidence:** The returned documents agree with evidence-based relevance judgments.

Our implementation has the machinery to measure retrieval. The recorded baseline is useful, but the draft labels still need independent verification.

### Check your understanding

1. Why do passing unit tests not prove high retrieval quality?
2. Why are only 15 of the 25 golden questions evaluated by the current runner?
3. How can Recall@5 be 100% while Precision@5 is 20%?
4. What does MRR@5 emphasize that recall does not?
5. Why is `check_benchmark_readiness()` different from `validate_benchmark()`?
6. What would you inspect before deciding that SEM-04 is a genuine retrieval failure?

## Where we go next

Evaluation shows **where** the retriever struggled. It does not automatically explain **why**. In [Chapter 6: Debugging BM25 Retrieval](06-bm25-debugging.md), we'll follow observed failures through tokenization, document frequency, scoring, and ranking, while keeping the benchmark evidence honest.

---

**Navigation:** [Previous: BM25 Retrieval](04-bm25-retrieval.md) · [Documentation index](README.md) · [Next: BM25 Debugging](06-bm25-debugging.md)
