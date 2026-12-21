# Chapter 6: Debugging BM25 When the Right Document Is Missing

*An evidence-first investigation of Nexora question SEM-04*

> **Reading this chapter on its own?** Nexora Technologies is a fictional company with a synthetic enterprise knowledge base. We built a Python retriever using `rank_bm25.BM25Okapi` and evaluated its ranked document results. This chapter explains a recorded failure without assuming you've read the earlier chapters. For the algorithm, see [Chapter 4: BM25 Retrieval](04-bm25-retrieval.md); for the metrics, see [Chapter 5: Retrieval Evaluation](05-retrieval-evaluation.md).

**Navigation:** [Previous: Evaluation](05-retrieval-evaluation.md) · [Documentation index](README.md) · [Next: BM25 V1 Lessons](07-bm25-conclusions.md)

## What you'll learn

- How to distinguish a retrieval miss from an ingestion, filtering, or benchmark-label problem.
- How query tokenization and document frequencies influence lexical scoring.
- Why common terms can contribute little useful ranking information.
- What negative IDF values mean in the observed BM25 setup.
- How to investigate a surprising top-five ranking without rewriting labels to improve the score.

## 1. A working search function can still give poor results

Imagine a Nexora employee asking what operational steps and controls are required for data classification. The retriever runs successfully. It returns five documents. There is no Python exception.

But the evaluation says none of those five documents matches the expected relevant ID.

This is a different kind of problem from a failed unit test. The code may be doing exactly what it was written to do, while its ranking is not useful for the question. The challenge is to find **where the mismatch begins**.

Our recorded example is **SEM-04**:

> What operational steps and controls are required during Nexora's data classification workflow?

The draft benchmark labels `SEC-108-v1.0` as relevant and requests status `active`. The recorded top-five results were:

1. `FAQ-602-v1.0`
2. `FAQ-601-v1.0`
3. `FAQ-604-v1.0`
4. `FAQ-603-v1.0`
5. `FAQ-605-v1.0`

Against that draft label, **Recall@5 = 0, Precision@5 = 0, and Reciprocal Rank@5 = 0**.

That is the observation. It does not yet tell us *why* the ranking happened or whether the relevance label has been independently validated.

## 2. Start by checking the evidence, not the algorithm

When a benchmark question fails, it's tempting to modify tokenization or scoring immediately. But first ask:

1. **Is the expected document actually relevant?** The benchmark is marked `0.1-draft`, and SEM-04 has `ground_truth_status: pending_corpus_review`. We must inspect `SEC-108-v1.0` and any other candidate sources before treating the label as authoritative.
2. **Was the expected document loaded?** If ingestion excluded it, changing BM25 scoring cannot help.
3. **Was it eligible for this query?** The runner passes `status_filter` to the retriever. A status mismatch can exclude an otherwise relevant document.
4. **Did it receive a score?** If so, how did that score compare with the returned FAQs?
5. **Did tokenization preserve the terms we thought we were searching for?**

This order separates **ground truth**, **data preparation**, **filtering**, and **ranking**. A zero retrieval metric by itself cannot identify which one failed.

## 3. What our tokenizer does to SEM-04

The shared `BM25Retriever._tokenize` method lowercases text, extracts certain enterprise identifiers, and then extracts word tokens using regular expressions. It does not remove stop words or stem related forms.

During the investigation, the recorded SEM-04 query tokens were:

`what, operational, steps, and, controls, are, required, during, nexora, s, data, classification, workflow`

Notice two things:

- Ordinary words such as `what`, `and`, and `are` remain in the query.
- The possessive `Nexora's` is split into `nexora` and `s` by the word-token regex.

This is not necessarily a software error. It is a design choice with scoring consequences. A lexical scorer only sees the tokens supplied to it; it does not automatically infer that *classified* and *classification* mean related things.

We should not assume every token contributes positively or equally. That leads us to document frequency.

## 4. Why common vocabulary can confuse lexical ranking

A word is useful for retrieval when it helps distinguish documents. If nearly every document contains *classification*, the presence of that word tells us little about which one answers the question.

The recorded investigation found that these terms each appeared in **all 40 documents**:

| Query term | Recorded document frequency |
|---|---:|
| `classification` | 40 |
| `workflow` | 40 |
| `controls` | 40 |
| `operational` | 40 |
| `data` | 40 |

Document frequency (DF) is the number of documents containing a term. **Inverse document frequency (IDF)** is a weight that generally reflects how informative a term is across the collection.

A rare term can distinguish one document from many others. A term present everywhere cannot do much to separate them. That is why repetitive synthetic vocabulary can be a genuine stress test for BM25.

## 5. Why did we see negative IDF values?

The observed scoring setup used `rank_bm25.BM25Okapi`. In our recorded diagnostic output, each of the five very common terms above had an IDF value of approximately:

`-0.004603164045211124`

**Important nuance:** Negative IDF is not a universal property of all BM25 variants. Different implementations define, smooth, or floor IDF differently. In this investigation, the values above are observed behavior from the implementation and corpus under test.

A negative term weight can lower a document's score when that term contributes to scoring. If many query terms are common and carry little or negative discrimination, their combined effects may make rankings unintuitive.

However, we should not conclude that negative IDF alone explains SEM-04. To prove causality, we would need to compare the contributions of the relevant query terms across the expected document and the top-ranked alternatives, while holding the corpus and query fixed.

## 6. Inspect individual document scores

The recorded investigation included these observations:

| Document | Diagnostic observation |
|---|---|
| `FAQ-602-v1.0` | Index 13; tokenized length 184; BM25 score approximately `-0.0617960171` |
| `SEC-108-v1.0` | Index 22; BM25 score approximately `-0.0767656423` |

For a ranking that sorts by **descending score**, `-0.0618` is higher than `-0.0768`. That explains why the FAQ can appear ahead of the policy in that comparison, despite both scores being negative.

The number 13 or 22 is the document's **position in the indexed corpus**, not its position in the returned ranking. This was an important debugging distinction: an index lookup tells us which score belongs to which document, while sorting determines the displayed result order.

The scores above are diagnostic snapshots, not universal scores for these documents. BM25 scores depend on the indexed corpus, tokenization, and query.

## 7. How the search method changes the result list

The actual `BM25Retriever.search()` implementation performs several steps after `get_scores(tokens)`:

1. Sorts all indexed documents by descending score, using document ID to break ties.
2. Skips documents with **no token overlap** with the query.
3. If a status was supplied, skips documents whose metadata status does not match it.
4. Returns up to `top_k` accepted `SearchResult` objects.

This matters because the highest raw score is not necessarily the first returned result if the document fails an acceptance rule. Also, a negative score is **not** automatically rejected. A document with token overlap and an eligible status can be returned even when its score is below zero.

To investigate a missing document, therefore, we need both the raw score and the result-selection rules. We should not equate “not in top five” with “never scored.”

## 8. What we know, what we suspect, and what remains open

Let's separate the evidence carefully.

### Established from recorded outputs and shared code

- SEM-04's top-five results did not contain the draft expected ID `SEC-108-v1.0`.
- Several query terms appeared in all 40 documents in the recorded analysis.
- Those common terms had small negative IDF values in the observed setup.
- `FAQ-602-v1.0` had a higher recorded score than `SEC-108-v1.0`.
- The retriever ranks by descending BM25 score and then applies overlap and optional status checks.

### Reasonable explanations to investigate

- Repetitive vocabulary reduced the discriminating power of important query terms.
- Tokenization and query wording may have affected term matching.
- Differences in term frequency and document length may have influenced the relative scores.

### Not yet established

- That `SEC-108-v1.0` is the only correct relevant document for SEM-04.
- That negative IDF was the sole or decisive cause of the miss.
- That a particular change to tokenization or IDF handling would improve the full benchmark without trade-offs.

This separation is what makes the debugging account educational rather than a retrospective guess.

## 9. What should we do with a failing benchmark?

A failure should trigger a repeatable investigation:

**First, verify the label.** Read the expected document and compare its evidence with the question. If other documents also answer the question, record that finding. Do not silently edit labels to make a score look better.

**Second, verify the candidate set.** Check whether the document was loaded and whether status/version filtering made it eligible.

**Third, inspect tokens.** Compare query tokens with document tokens. Look for different word forms, duplicated identifier tokens, and generic terms.

**Fourth, inspect scoring.** Record document frequencies, IDF values, document lengths, and raw scores for both expected and returned documents.

**Fifth, examine the ranking and cutoff.** A relevant document at rank six is a different failure from a document that was never indexed.

**Finally, preserve the baseline.** Any future experiment should be compared against the same evidence-grounded benchmark rather than retroactively changing the recorded result.

Our project deliberately preserved BM25 V1 as a baseline instead of treating a single failure as a reason to rewrite the implementation immediately.

## 10. What did this investigation teach us?

SEM-04 is a useful case because the program ran, but the returned results did not match the draft relevance judgment. The investigation exposed several layers of a retrieval system:

- **Corpus design** affects how distinctive words are.
- **Tokenization** determines which strings BM25 actually scores.
- **BM25's IDF behavior** depends on the term distribution and implementation.
- **Ranking and filters** determine what the user sees.
- **Evaluation labels** determine what the benchmark calls success or failure.

The central lesson is not “BM25 is broken.” It is that **retrieval quality must be investigated through evidence across the entire pipeline**.

### Check your understanding

1. Why is a zero Recall@5 score not enough to identify a root cause?
2. What does DF=40 mean in a 40-document corpus?
3. Why can `-0.0618` rank ahead of `-0.0768`?
4. What is the difference between corpus index 22 and retrieval rank 22?
5. Why must we verify `SEC-108-v1.0` against the actual question before treating SEM-04 as a confirmed retrieval failure?
6. Which observations would you record before trying a new scoring or tokenization strategy?

## Where we go next

We have now seen the complete BM25 V1 journey: preparing documents, ranking them, measuring results, and investigating failures. The final chapter brings those lessons together without claiming that we built an end-to-end LLM generation system.

Continue to [Chapter 7: BM25 V1 Results and Lessons Learned](07-bm25-conclusions.md).

---

**Navigation:** [Previous: Retrieval Evaluation](05-retrieval-evaluation.md) · [Documentation index](README.md) · [Next: BM25 V1 Conclusions](07-bm25-conclusions.md)

