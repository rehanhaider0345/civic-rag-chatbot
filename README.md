<div align="center">

<img src="static/favicon.svg" alt="Civic AI logo" width="84" />

# Civic AI

**Your civic assistant for Pakistan.**

A RAG chatbot that tells citizens who to contact and what to do about garbage, water, electricity, gas, roads, crime and emergencies, and drafts formal complaint letters to the right authority.

[**Live demo →**](https://civic-rag-chatbot.vercel.app) &nbsp;·&nbsp; [Requirements & QA report](docs/REQUIREMENTS.md)

![Python](https://img.shields.io/badge/Python_3.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white)
![Groq](https://img.shields.io/badge/Groq_LLM-F55036?logoColor=white)
![RAG](https://img.shields.io/badge/Hybrid_RAG-Model2Vec_+_BM25-0f7a5a)
![NumPy](https://img.shields.io/badge/NumPy-013243?logo=numpy&logoColor=white)
![Tests](https://img.shields.io/badge/tests-90_passing-2ea44f)
![Vercel](https://img.shields.io/badge/Vercel-000000?logo=vercel&logoColor=white)

<img src="docs/demo.gif" alt="Asking about uncollected garbage, getting the helpline and steps, then a drafted complaint letter, then switching to dark mode" width="100%" />

<sub>Ask a question → get the right authority, helpline and steps with sources → turn it into a formal complaint letter in one click.</sub>

</div>

---

## Why

When garbage piles up or the power goes out, most people don't know which department to call, what the helpline is, or how to write a complaint that gets action. Civic AI answers in seconds, in English or Roman Urdu, from a curated knowledge base of Pakistani authorities, and drafts the complaint for you.

## Screenshots

| Answer with sources | Dark mode |
|---|---|
| <img src="docs/screenshots/chat-light.png" alt="Answer about garbage collection with topic, match score and sources" /> | <img src="docs/screenshots/chat-dark.png" alt="Answer with a table in dark mode" /> |

| Welcome screen | Welcome (dark) |
|---|---|
| <img src="docs/screenshots/welcome-light.png" alt="Welcome screen with topic cards" /> | <img src="docs/screenshots/welcome-dark.png" alt="Welcome screen in dark mode" /> |

<table>
<tr>
<td width="58%"><img src="docs/screenshots/letter-light.png" alt="A drafted complaint letter with copy and download buttons" /></td>
<td width="21%"><img src="docs/screenshots/mobile-chat.png" alt="Mobile chat" /></td>
<td width="21%"><img src="docs/screenshots/mobile-drawer.png" alt="Mobile navigation drawer with emergency helplines" /></td>
</tr>
<tr>
<td align="center"><sub>Drafted complaint letter</sub></td>
<td align="center"><sub>Mobile</sub></td>
<td align="center"><sub>Mobile menu</sub></td>
</tr>
</table>

## Features

**Answers**
- Grounded in a curated knowledge base of Pakistani authorities, helplines and complaint procedures (LWMC, WASA, KWSB, LESCO, K-Electric, SNGPL, SSGC, Rescue 1122, police and more)
- **Hybrid retrieval**: semantic search (Model2Vec embeddings) blended with BM25 keyword scoring, with a boost for documents on the detected topic
- **Groundedness guard**: any helpline-like number not found in the retrieved context triggers a corrective regeneration, then a visible warning
- Seven topics detected in English and Roman Urdu; replies in the user's language and script
- Emergencies first: danger-related questions start with the right number and safety steps
- Follow-ups understand context: *"write a complaint letter for this"* keeps the earlier topic
- Polite refusals for off-topic questions; instant replies to greetings without an LLM call

**Complaint letters**
- Formal letters or emails addressed to the right authority for the topic and city, with `[PLACEHOLDERS]` for missing details
- Copy, or download as `.txt`; follow-ups to translate it to Urdu or make it firmer

**Experience**
- Light, dark and **system** themes, each designed separately
- Saved conversations (in your browser), recent chats, regenerate and retry
- Topic tag, retrieval-match meter and source citations on every answer
- One-tap emergency helplines: 15, 1122, 115, 1199
- Fully responsive with a slide-in drawer on phones; keyboard shortcuts

## How it works

```
                 ┌──────────────────────── Flask API (/get) ─────────────────────────┐
 Browser  ──────►│ validate · rate-limit                                             │
 (vanilla JS)    │   │                                                               │
                 │   ├─ small talk? ──► instant reply                                │
                 │   ├─ intent (7 topics, EN + Roman Urdu) · letter request?         │
                 │   ├─ follow-up? inherit topic, expand query with previous turn    │
                 │   ├─ hybrid retrieval: 0.7 · cosine(Model2Vec) + 0.3 · BM25      │
                 │   ├─ Groq LLM (gpt-oss-120b, auto-fallback) with multi-turn chat  │
                 │   └─ groundedness guard on phone numbers ─► answer + sources      │
                 └───────────────────────────────────────────────────────────────────┘
```

The embedding model is bundled in the repo (30 MB, no PyTorch), so the whole serverless function is about 110 MB and cold-starts quickly on Vercel.

## Quality engineering

- **90 automated tests** (pytest): intent detection, letter detection, small talk, retrieval quality gates, pipeline logic, the groundedness guard, and the API contract (validation, rate limiting, status codes, security headers)
- **Retrieval evaluation** on 27 labelled questions (`python -m scripts.eval_retrieval`):

  | Method | hit@1 | hit@3 | MRR |
  |---|---|---|---|
  | Dense only | 0.44 | 0.85 | 0.66 |
  | BM25 only | 0.63 | 0.81 | 0.74 |
  | Hybrid | 0.70 | 0.96 | 0.83 |
  | **Hybrid + topic boost** (production) | **0.78** | **0.96** | **0.88** |

- **Live evaluation** against production found the model inventing gas helplines. That led to the groundedness guard
- **Security**: input limits, history sanitisation (no injected `system` turns), per-IP rate limiting, DOMPurify-sanitised Markdown, CSP and other security headers, secrets only in environment variables
- Functional and non-functional requirements, traced to tests, plus the 21 defects found and fixed: [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md)

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | Vanilla JS, hand-built CSS design system (tokens for light and dark themes), Lucide icons, marked + DOMPurify |
| Backend | Python, Flask |
| Retrieval | Model2Vec `potion-base-8M` static embeddings, NumPy vector index, BM25 |
| LLM | Groq API, `openai/gpt-oss-120b` by default (configurable, automatic fallback) |
| Quality | pytest, ruff, retrieval evaluation script |
| Hosting | Vercel (serverless Python) |

## Project structure

```
app.py                 # Flask app: routes, validation, rate limiting, security headers
config.py              # All settings in one place
rag/
├── pipeline.py        # Small talk → intent → retrieval → generation → citations
├── intent.py          # Topic + small-talk detection (EN + Roman Urdu)
├── action_handler.py  # Detects letter requests, builds the drafting prompt
├── retriever.py       # Hybrid dense + BM25 search
├── embeddings.py      # Model2Vec wrapper
├── generator.py       # Groq calls, prompt, groundedness guard, model fallback
└── ingest.py          # Builds data/index from data/documents
data/documents/        # Knowledge base (7 guides)
templates/, static/    # UI
tests/                 # pytest suite + labelled eval set
scripts/               # Retrieval evaluation
docs/                  # Requirements, QA report, screenshots
```

## Running locally

Requirements: Python 3.10 or newer and a free [Groq API key](https://console.groq.com/keys).

```bash
git clone https://github.com/rehanhaider0345/civic-rag-chatbot.git
cd civic-rag-chatbot
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
echo "GROQ_API_KEY=your_key" > .env
python app.py                      # http://localhost:5000
```

```bash
pytest -q                          # run the tests
python -m scripts.eval_retrieval   # retrieval metrics
python -m rag.ingest               # rebuild the index after editing data/documents
```

Optional environment variables: `GROQ_MODEL` (default `openai/gpt-oss-120b`), `RATE_LIMIT_PER_MIN` (default 20).

## Deployment

Pushing to `main` deploys to Vercel automatically. Set `GROQ_API_KEY` in the Vercel project settings. `GET /health` reports the index and model status.

## Roadmap

- [ ] Stream answers token by token
- [ ] Shared rate-limit store (Redis) across serverless instances
- [ ] More cities and departments in the knowledge base; Urdu-script documents
- [ ] Answer-quality evaluation with an LLM judge in CI

## Author

**Syed Muhammad Rehan Haider**: [GitHub](https://github.com/rehanhaider0345) · [LinkedIn](https://linkedin.com/in/syedrehanhaider0345)
