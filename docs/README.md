# Advanced Agentic RAG: Documentation

This documentation explains the first stage of the **Advanced Agentic RAG** project, using a synthetic Nexora Technologies knowledge base to demonstrate document ingestion, BM25 retrieval, evaluation, and debugging.

## Chapters

| Chapter | Topic | What you'll learn |
|---|---|---|
| [1. RAG Fundamentals](01-rag-fundamentals.md) | RAG concepts and architecture | Why retrieval matters and how RAG works. |
| [2. Nexora Knowledge Base](02-nexora-knowledge-base.md) | Enterprise document corpus | How the synthetic knowledge base is organized. |
| [3. Document Ingestion](03-document-ingestion.md) | Markdown and metadata | How documents are loaded and prepared for search. |
| [4. BM25 Retrieval](04-bm25-retrieval.md) | Keyword search | How tokenization, scoring, ranking, and filtering work. |
| [5. Retrieval Evaluation](05-retrieval-evaluation.md) | Tests and metrics | How golden questions, Recall@K, Precision@K, and MRR assess retrieval. |
| [6. BM25 Debugging](06-bm25-debugging.md) | SEM-04 case study | How to investigate unexpected retrieval rankings. |
| [7. BM25 V1 Conclusions](07-bm25-v1-conclusions.md) | Baseline and lessons | What BM25 V1 established and which limitations remain. |

**Start here:** [Chapter 1: RAG Fundamentals](01-rag-fundamentals.md)

> **Note:** BM25 V1 benchmark results are provisional. Most relevance labels still require verification against the source documents.