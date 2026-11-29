# Civic AI Assistant — RAG Chatbot for Pakistani Civic Issues

An AI assistant that helps citizens with garbage collection, water supply, electricity outages and emergencies in Pakistan. It answers from a curated knowledge base of authorities, helplines and complaint procedures, and can draft formal complaint letters.

## How it works

```
User query ─► Intent detection ─► Hybrid retrieval ─► Groq LLM ─► Answer + sources + confidence
                (keyword rules)    dense + BM25
```

- **Embeddings:** [Model2Vec](https://github.com/MinishLab/model2vec) `potion-base-8M` static embeddings (bundled, no PyTorch, fast serverless cold starts)
- **Retrieval:** hybrid search, combining cosine similarity over a NumPy vector index with BM25 keyword scoring
- **Generation:** Groq API (default `openai/gpt-oss-120b`, configurable via `GROQ_MODEL`, auto-fallback if a model is retired), with intent-specific system prompts
- **Actions:** detects requests like "write a complaint letter" and drafts them addressed to the right authority
- **Memory:** recent chat history is passed as context
- **Stack:** Flask, NumPy, Groq, vanilla JS frontend, deployed on Vercel

## Run locally

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
echo "GROQ_API_KEY=your_key" > .env
python app.py            # http://localhost:5000
```

Rebuild the index after editing `data/documents/*.txt`:

```bash
python -m rag.ingest
```

## Deploy (Vercel)

Import the repo in Vercel and set the `GROQ_API_KEY` environment variable. Vercel detects the Flask `app` in `app.py` automatically.
