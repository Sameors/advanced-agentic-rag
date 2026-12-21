# Chapter 1: Understanding RAG and Why Retrieval Matters

*An introduction through a fictional enterprise example, with a clear distinction between a complete RAG system and the BM25 retrieval system built in this repository.*

## What you'll learn

By the end, you'll understand why an LLM alone may not answer an organization's questions reliably, what information retrieval contributes, how retrieval and generation fit together, and where our BM25 V1 implementation stops. We'll follow one question throughout the chapter rather than introducing a new topic without explaining why it matters.

## 1. Let's start with a question

Imagine you've just joined **Nexora Technologies**, our fictional company. Your manager asks you to check the company's current data classification requirements before sharing a document with another team.

You open an AI assistant and ask:

> What are Nexora's current data classification requirements?

The assistant might explain familiar categories such as public, internal, confidential, and restricted information. It might even give practical advice about handling sensitive files. The response sounds useful.

But stop for a moment. **How does the assistant know which rules Nexora actually uses?**

Perhaps Nexora has a different classification scheme. Perhaps a policy was updated last week. Perhaps there is a special process for one type of document. A sensible-sounding answer about common industry practice is not necessarily the answer to *Nexora's* question.

This is the problem we want to solve. We are not trying to make the assistant sound more confident. We want it to find the information that supports an answer.

To see why that is necessary, let's first understand what the language model can and cannot do.

## 2. Why can't an LLM answer every question?

A **large language model (LLM)** is trained to work with language. It can explain concepts, summarize text, write code, and answer many questions. During training, it learns patterns and relationships from data. When we give it a prompt, it uses what it has learned together with the context supplied in that request to produce a response.

For example, ask:

> What does data classification mean?

The model can explain the general concept. That's a question about widely discussed knowledge.

Now ask:

> Which Nexora document defines the currently approved classification procedure?

This is different. The model needs a specific source from a particular company. It does not automatically have access to Nexora's internal documents. Even if its training included a similar policy, it cannot safely assume that policy applies here.

### A little technical detail: what happens when we ask a question?

Most modern generative LLMs process text as **tokens**. Tokens are units defined by the model's tokenizer; they can be complete words, pieces of words, punctuation, or other text fragments. Transformer-based models use mechanisms such as attention to represent relationships among those tokens. Many generate text one token at a time, predicting possible next tokens from the available context.

That process can produce excellent explanations. But predicting plausible language is not the same as checking an authoritative policy. A model can produce a detailed statement that is unsupported, sometimes called a **hallucination**.

There are two important sources of information in an LLM request:

- **What the model learned during training:** useful general patterns and knowledge, but not a guaranteed database of current facts.
- **What the application provides at request time:** instructions, the user's question, and possibly relevant document excerpts.

The second source gives us an opportunity. If we supply the correct Nexora policy excerpt, the model can use it while answering. It may still make mistakes, so the application must check how well the answer follows the evidence.

### Why not paste the entire knowledge base into the prompt?

For a single short document, pasting text into a prompt can work. But an enterprise may have hundreds or thousands of documents. Models have context-window limits, large prompts cost time and tokens, and unrelated or conflicting documents make it harder to identify the right evidence. More importantly, we should never send documents that the user is not authorized to access.

So our next question is no longer *“Can the model write an answer?”* It is **“Where do we find the right information to give the model?”**

## 3. Where does the correct information live?

At Nexora, the answer may be stored in a policy, a technical decision record, a runbook, or an FAQ. These documents together form an **enterprise knowledge base**.

Our learning project uses **40 synthetic Nexora documents**. They are fictional, which lets us experiment without using confidential company material. The collection includes different kinds of enterprise knowledge, such as security policies, architecture decisions, operational runbooks, business documents, technical notes, and FAQs.

Why does document design matter? Imagine two files discussing the same topic:

- An older policy that has been superseded.
- A newer policy that is currently applicable.

Both might contain the phrase *data classification*. A search system that only checks word matches might return the old one. That's why our project also parses YAML metadata and handles document lifecycle and version information.

The broader lesson is that **finding a document is not enough; we must find an applicable document**. In a real enterprise application, user authorization is another independent requirement. Our BM25 V1 milestone should not be mistaken for a production permission-enforcement system.

Now we know where the answer might live. But how does software find it among many documents?

## 4. How do we find the right document?

This is the job of **information retrieval**.

Think of a library. If you ask a librarian for a book about a particular topic, they do not read every book aloud. They search the catalogue, narrow down the options, and point you toward likely matches. A retriever performs a similar job with digital information.

For our running question, a retrieval system receives:

> What are Nexora's current data classification requirements?

It searches the document collection and returns a ranked set of potentially relevant documents. It does **not** automatically write the final answer in natural language.

A simplified retrieval workflow looks like this:

1. **Load documents.** Read the Markdown files and their metadata.
2. **Prepare the text.** Normalize it into a form suitable for matching.
3. **Apply eligibility rules.** Handle lifecycle and version constraints so inapplicable documents are not treated as current evidence.
4. **Score and rank.** Estimate which eligible documents are most relevant to the query.
5. **Return results.** Provide the highest-ranked documents, often called the *top k* results.

Depending on the implementation, filtering may happen before or after scoring. What matters is that the returned results satisfy the intended rules.

This raises a useful question: **How can a program decide that one document is more relevant than another?**

## 5. How does retrieval decide what is relevant?

One straightforward idea is to compare the words in the question with the words in the documents. This is called **lexical retrieval**.

Suppose the question includes *data*, *classification*, and *requirements*. A document containing those terms is a candidate. But counting matching words alone creates problems:

- A long document may repeat a term many times without being the best answer.
- A common word may appear in almost every document and tell us little about relevance.
- A shorter document may contain the exact information in only a few sentences.
- A user may phrase a question differently from the document's wording.

### Where BM25 helps

**BM25** is a lexical ranking method that weighs term matches more carefully. For example, imagine one short policy mentions “classification requirements” twice, while a long FAQ repeats “classification” twenty times in unrelated questions. Simply counting matches could favor the FAQ. BM25 reduces this problem by balancing term frequency against document length and how common the term is across the collection. In common formulations, it considers:

- **Term frequency:** how often a query term appears in a document, with diminishing returns.
- **Document frequency / inverse document frequency (IDF):** how informative a term is across the collection.
- **Document length:** a normalization factor so longer documents do not win simply because they contain more words.

For a simple intuition, if *classification* appears in nearly every Nexora document, it is not very useful for telling them apart. A distinctive identifier or unusual technical term may provide a stronger clue.

Our BM25 V1 implementation tokenizes queries and document text, scores candidates, and returns ranked results. The exact tokenizer behavior and BM25 formula belong in Chapter 4, where we can examine the actual Python code rather than inventing details here.

### What about different wording?

Lexical matching has a natural limitation: a question and a relevant document can express the same idea using different words. Even when the document is relevant, the query terms may not match it well enough to rank highly.

That is one reason we evaluate retrieval instead of assuming it works. But before discussing tests, we need to connect retrieval to the larger idea of RAG.

## 6. How does retrieval become RAG?

We've reached a turning point. We now have two separate capabilities:

1. An **LLM** that can explain and write responses but may lack Nexora-specific facts.
2. A **retriever** that can find potentially relevant Nexora documents but does not write a conversational answer.

**Retrieval-Augmented Generation (RAG)** connects them.

A basic RAG application receives the user's question, retrieves relevant evidence, includes that evidence in the model's input context, and asks the model to answer using it.

Let's return to our employee's question:

> What are Nexora's current data classification requirements?

In a conceptual RAG application:

1. The retriever looks for applicable Nexora policy material.
2. The application selects the relevant passages and keeps their source identifiers.
3. It gives the LLM both the original question and the selected passages.
4. The LLM produces an answer based on that context.
5. The application can show citations and check whether claims are supported.

The word **augmented** means the model receives additional information at request time. It does not mean the model has been retrained on the documents.

### Does RAG guarantee a correct answer?

No. The retriever may miss the right source, the context builder may omit an important condition, or the LLM may misunderstand the supplied text. An answer with a citation can still be wrong if the citation does not support the claim.

The value of RAG is that it creates a way to bring inspectable evidence into the response process. Reliability still depends on the quality of each step.

Now let's step back and see how these steps fit together as a system.

## 7. Understanding the complete RAG architecture

A useful way to understand RAG is to separate **preparing the knowledge base** from **answering a question**.

### Part A: Preparing information

Before anyone asks a question, the application needs searchable source material:

- Read source files.
- Parse their content and metadata.
- Validate or filter document status and versions.
- Build the structures needed for search.

Some systems divide documents into smaller passages or *chunks*. Others search whole documents. That choice affects how much context is returned and how precisely a result points to the answer.

### Part B: Handling a question

The preparation stage makes documents searchable. The question-answering stage uses that prepared collection. In the simplest conceptual design, the retriever returns evidence first; only then does an LLM receive the selected evidence as context. This separation makes it easier to test each responsibility independently.

When a question arrives, the conceptual pipeline is:

**Question → Retrieval → Evidence selection → LLM prompt → Generated answer → Source and quality checks**

Each arrow is a boundary where information can be lost or distorted. For example:

| Stage | What could go wrong? | What to inspect |
|---|---|---|
| Document preparation | An old version is treated as current | Parsed metadata and lifecycle tests |
| Retrieval | The right document is not in the top five | Ranked results and relevance labels |
| Evidence selection | A condition or exception is omitted | Selected passage versus full source |
| Generation | The answer adds an unsupported claim | Answer compared with evidence |
| Delivery | A user sees material they should not access | Authorization and disclosure controls |

Notice that the last three stages describe a **conceptual complete RAG system**, not capabilities already implemented in our BM25 V1 project.

### Why keep retrieval and generation separate?

Suppose the assistant gives the wrong classification requirement. Was the correct document missing from the search results? Or was it retrieved correctly but misinterpreted by the LLM?

Those are different bugs. If we evaluate retrieval on its own, we can identify the first kind before introducing the second. That is exactly why our project began with BM25.

## 8. Where our BM25 V1 implementation fits

Our completed first milestone focuses on **document preparation, retrieval, and retrieval evaluation**. We have not claimed an implemented LLM answer-generation pipeline.

The recorded milestone includes:

- **40** synthetic Nexora enterprise documents.
- Markdown ingestion and YAML metadata parsing.
- Lifecycle and version filtering.
- BM25 lexical retrieval.
- **25** golden evaluation questions.
- Retrieval evaluation using Recall@5, Precision@5, and MRR@5.
- **53** automated tests passing at the recorded checkpoint.

### How did we measure it?

We did not want to rely on a few search results that merely looked good. We created questions with expected relevant documents, then compared the retriever's ranked output with those relevance judgments.

Three metrics help us see different aspects of quality:

- **Recall@5:** Of the documents judged relevant for a question, what fraction appeared in the first five results?
- **Precision@5:** Of the first five results, what fraction were judged relevant?
- **MRR@5:** How early did the first relevant result appear, averaged across questions? A query with no relevant result in the first five contributes zero.

Our recorded BM25 V1 baseline was:

| Metric | Recorded result |
|---|---:|
| Recall@5 | 80.00% |
| Precision@5 | 18.67% |
| MRR@5 | 76.67% |

These are **retrieval metrics**, not measures of LLM answer quality. For example, a high Recall@5 means relevant labeled documents were often present among the first five results; it does not tell us whether an LLM would interpret those documents correctly. Their interpretation depends on the evaluated questions and verified relevance labels. We will examine those details in the evaluation chapter.

### A failure taught us something important

One investigated question, **SEM-04**, concerned operational steps and controls during Nexora's data classification workflow. The recorded top-five results were FAQs rather than the expected relevant material, giving that question zero recall and precision at five in the observed run.

We investigated tokenization, term distribution, document scores, and ranking. Some query terms appeared in all 40 documents. In the BM25 scoring behavior observed in this project, certain very common terms received small negative IDF values. **This is not a universal property of every BM25 formula or library**; the exact handling of IDF depends on the implementation.

Why mention a failure in an introductory chapter? Because it makes the central lesson real: **retrieval is an engineering problem that needs evidence and tests, not just a search function that runs without errors.**

We preserved the BM25 V1 baseline rather than changing benchmark labels simply to improve the numbers. The detailed investigation belongs in Chapter 6.

### What have we not built yet?

For clarity, the recorded BM25 V1 milestone does not establish an LLM generation stage, end-to-end answer-quality evaluation, or production-grade authorization. This chapter describes those elements to explain RAG architecture, not to claim they exist in the repository.

## 9. Putting the journey together

Let's revisit the question that started the chapter:

> What are Nexora's current data classification requirements?

At first, we might have expected an LLM to answer directly. Then we saw why that would be risky: the model may know the general topic without knowing Nexora's actual current policy.

We identified the likely source of truth: the enterprise knowledge base. We learned why documents need metadata and version rules, how retrieval searches for relevant information, and why BM25 ranks lexical matches rather than generating answers.

Finally, we connected retrieval to generation to understand the broader RAG pattern. The result is a clear division of responsibilities:

- **Documents** provide the potential evidence.
- **Retrieval** finds and ranks relevant, eligible material.
- **Generation** can turn selected evidence into a readable response.
- **Evaluation and safeguards** help us discover when any of those steps fail.

### Check your understanding

1. Why might an LLM explain data classification correctly but still answer Nexora's policy question incorrectly?
2. Why is a superseded document a problem even when its text matches the query?
3. What does BM25 return, and what does it *not* return?
4. Why might a word appearing in every document be less useful for ranking?
5. Does Recall@5 tell us whether a generated answer is correct?
6. Which parts of the conceptual RAG architecture are actually included in BM25 V1?

## Where we go next

We now understand **why** retrieval matters. But a retriever can only be as useful as the documents it searches. Before writing a search algorithm, we need a knowledge base that represents realistic enterprise questions, document types, and versions.

That leads naturally to **Chapter 2: Designing the Nexora Enterprise Knowledge Base**, where we'll examine why the synthetic corpus was created and how its structure supports meaningful retrieval tests.

---


