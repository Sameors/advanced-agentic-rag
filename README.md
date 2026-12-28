# Production RAG: from demo to production

Most RAG demos work on five documents and one question. This project shows what it takes to make one work in a company.

RAG (retrieval-augmented generation) lets an AI look up documents before it answers. If the search finds the wrong document, the answer is wrong too. So this project starts with the search and improves it one step at a time.

## How it works

- **One system:** a RAG assistant over the documents of a company called Nexora.
- **One set of test questions:** every change is measured on the same questions, before and after.
- **Honest results:** when a change makes things worse, that is shown too.

The steps go from keyword search and evaluation to embeddings, chunking, hybrid search, reranking, agentic retrieval and trustworthy answers. After that come the production topics: access control, security, monitoring and cost.

This is the code for the YouTube series **Production RAG**.

## Run it

You need Git and Python 3.11 or newer.

```
git clone https://github.com/Sameors/advanced-agentic-rag
cd advanced-agentic-rag
python -m pip install -e .
python demo/demo_ep01.py ask "how long do we keep audit logs?"
```

## Where to find things

- [demo](demo/README.md): the demos from the videos
- [docs](docs/README.md): written explanations
- `evals`: the test questions
- `src`: the code

> **Nexora is a fictional company created for this project.** It has no connection to any real company with the same or a similar name. All Nexora documents are made up. The code and the search results are real.