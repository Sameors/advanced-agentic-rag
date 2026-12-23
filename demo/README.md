# Run the episode 1 demo

You need Python 3.11 or newer and Git. The demo installs only two small packages.

```
git clone https://github.com/Sameors/advanced-agentic-rag
cd advanced-agentic-rag
python -m pip install rank-bm25 pyyaml
python demo/demo_ep01.py 1
```

| Command | What it shows |
|---|---|
| `python demo/demo_ep01.py 1` | Both versions of the policy tie, and the old one comes first |
| `python demo/demo_ep01.py 2` | Only active documents, so the current policy comes first |
| `python demo/demo_ep01.py 3` | The same question in everyday words, and the search fails |
| `python demo/demo_ep01.py test` | 15 test questions, and which ones find the expected documents |
| `python demo/demo_ep01.py ask "your own question"` | Try your own wording |

Nothing here calls an AI model. The output is a ranked list of documents.
