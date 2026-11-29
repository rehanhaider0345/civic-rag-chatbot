# Requirements and Quality Engineering

This document lists what Civic AI must do (functional requirements), how well it must do it (non-functional requirements), how each requirement is verified, and the defects found and fixed during the quality review.

Verification layers: unit and API tests (90, pytest), a retrieval benchmark, and a live end-to-end evaluation against production covering civic, Roman Urdu, follow-up, off-topic, greeting and invalid-input cases.

## 1. Scope

Civic AI helps citizens of Pakistan with civic problems: garbage and sanitation, water and drainage, electricity, gas, roads and streetlights, crime and police, and emergencies. It answers from a curated knowledge base, points users to the right authority and helpline, and drafts formal complaint letters.

Out of scope: legal advice, filing complaints on the user's behalf, real-time outage data, and topics unrelated to civic services.

## 2. Functional requirements

| ID | Requirement | Verified by |
|---|---|---|
| FR-1 | Answer civic questions using retrieved knowledge-base passages (RAG). | `test_pipeline.py::test_normal_question`, live smoke test |
| FR-2 | Detect the topic of a question (7 topics + general), in English and Roman Urdu, using whole-word matching. | `test_intent.py` (27 cases) |
| FR-3 | Draft a formal complaint letter or email addressed to the right authority when the user explicitly asks for one, and not for ordinary questions that contain words like "apply" or "email". | `test_actions.py` (16 cases) |
| FR-4 | Understand follow-ups ("write a letter for this", "how do I escalate it?") using the earlier conversation, for both topic and retrieval. | `test_pipeline.py::test_followup_inherits_topic_and_drafts_letter` |
| FR-5 | Reply instantly to greetings, thanks, goodbyes and "what can you do?" without calling the LLM. | `test_intent.py::test_smalltalk`, `test_pipeline.py::test_smalltalk_skips_llm` |
| FR-6 | Decline off-topic questions politely and steer back to civic help, without citing sources. | System prompt rule 4, `test_pipeline.py::test_off_topic_question_cites_nothing`, live eval |
| FR-7 | Prioritise the emergency number and safety steps when someone may be in danger. | System prompt rule 3, `INTENT_PROMPTS["emergency"]` |
| FR-8 | Show the topic, a retrieval-match score and the knowledge-base sources for each answer. Cite only on-topic sources close to the best match (max 3). | `test_pipeline.py::test_weak_sources_not_cited`, `test_citations_stay_on_topic` |
| FR-9 | Reply in the user's language (English, Urdu or Roman Urdu). | System prompt rule 6 |
| FR-10 | Save conversations in the browser, list recent chats, and allow opening, deleting and starting new chats. | Manual UI test |
| FR-11 | Copy any answer; copy or download a drafted letter as `.txt`; regenerate the last answer; retry after an error. | Manual UI test |
| FR-12 | Light, dark and system themes; one-tap emergency helplines (`tel:` links). | Manual UI test, screenshots |
| FR-13 | Expose `/health` reporting index and model status without revealing secrets or spending tokens. | Live check |

## 3. Non-functional requirements

| ID | Category | Requirement | How it is met / verified |
|---|---|---|---|
| NFR-1 | Accuracy (retrieval) | hit@3 ≥ 0.90 and MRR ≥ 0.75 on the labelled evaluation set | Production retrieval scores hit@3 0.96, MRR 0.88. Enforced in CI by `test_retrieval.py` |
| NFR-2 | Groundedness | Phone numbers, URLs and procedures must come from the knowledge base; never invented | System prompt rule 1, plus a **groundedness guard**: phone-like numbers not in the retrieved context trigger one corrective regeneration, then a visible warning. `test_generator.py` (guard tests) |
| NFR-3 | Performance | Typical answer in < 5 s; small talk in < 1.5 s | Measured on Vercel: about 3 s for RAG answers, about 1 s for small talk. `reasoning_effort=low`, `latency_ms` returned on every response |
| NFR-4 | Deployability | Serverless bundle well under Vercel's 250 MB limit; no PyTorch | About 110 MB: Model2Vec static embeddings (30 MB) and a NumPy index |
| NFR-5 | Availability / resilience | If the configured LLM is retired, switch to an available model automatically. If it is rate-limited or erroring, retry once on a backup model. LLM calls time out at 25 s with 1 retry. Failures return a clear message with emergency numbers, not a crash | `test_generator.py::test_model_fallback_when_default_retired`, `test_generate_empty_or_error_is_graceful`, `test_backup_model_used_when_primary_rate_limited`, `test_api.py::test_llm_down_returns_503` |
| NFR-6 | Security: input | Message ≤ 1000 chars, body ≤ 64 KB, history must be well-formed user/assistant turns (no injected `system` roles), each ≤ 2000 chars | `test_api.py::test_chat_rejects_bad_input`, `test_history_is_sanitised`, `test_body_too_large` |
| NFR-7 | Security: abuse | Per-IP rate limit (20 requests/min, configurable) to protect the API key | `test_api.py::test_rate_limit` |
| NFR-8 | Security: output | LLM Markdown is sanitised with DOMPurify before rendering. CSP, `X-Frame-Options`, `nosniff`, `Referrer-Policy` and `Permissions-Policy` headers | `test_api.py::test_home_page` |
| NFR-9 | Security: secrets | API key only in environment variables; never logged or returned | `/health` returns booleans only |
| NFR-10 | Correct HTTP semantics | 400 invalid input, 404/405 JSON errors, 413 too large, 429 rate limited, 500 crash, 503 LLM unavailable | `test_api.py` |
| NFR-11 | Usability | Responsive from 360 px phones to desktop; drawer navigation on mobile; keyboard shortcuts (`⌘/Ctrl K` new chat, `/` focus, `Esc` close) | Screenshots, manual test |
| NFR-12 | Accessibility | Labelled controls, `aria-live` thread, visible focus rings, `prefers-reduced-motion` respected, sufficient contrast in both themes | Manual review |
| NFR-13 | Maintainability | Lint (ruff) and tests run on every push in GitHub Actions; configuration centralised in `config.py` | `.github/workflows/ci.yml` |
| NFR-14 | Observability | Structured log line per request (intent, action, latency); full tracebacks for failures | `app.py`, `rag/*` loggers |

## 4. Retrieval evaluation

27 labelled questions (English, Roman Urdu, city-specific, paraphrased) in [`tests/eval_set.py`](../tests/eval_set.py). Roman Urdu words (*bijli*, *pani*, *kachra*…) are expanded with English terms before search. Run `python -m scripts.eval_retrieval`:

| Method | hit@1 | hit@3 | MRR |
|---|---|---|---|
| Dense only (Model2Vec) | 0.44 | 0.85 | 0.66 |
| BM25 only | 0.63 | 0.81 | 0.74 |
| Hybrid (0.7 dense + 0.3 BM25) | 0.70 | 0.96 | 0.83 |
| **Hybrid + topic boost** (production) | **0.78** | **0.96** | **0.88** |

A weight sweep from 0.3 to 0.8 found 0.6 to 0.8 best; 0.7 is used. Chunks from documents on the detected topic get a +0.1 boost.

## 5. Defects found and fixed

| # | Defect | Impact | Fix |
|---|---|---|---|
| D-1 | `generator.py` called `genai.configure` without importing `genai` | Every request crashed | Removed the unused Gemini code |
| D-2 | PyTorch + sentence-transformers (about 2 GB) | Could not deploy to Vercel | Model2Vec static embeddings + NumPy index |
| D-3 | Hard-coded Groq model was retired | Every answer failed | Configurable model with automatic fallback |
| D-4 | Intent detection matched substrings ("power" in "empowerment", "fire" in "fired") and the first match won ("help" meant emergency) | Wrong topic, wrong prompt | Whole-word regex, scoring, urgency tie-break |
| D-5 | "apply", "email" and "format" triggered letter drafting | "How do I apply for a connection?" returned a letter | Verb + document patterns, question guard |
| D-6 | Follow-ups lost context: "Write a complaint email for this" had topic *general* and retrieved random passages | Generic or wrong letters | Topic inheritance + query expansion from the previous user turn |
| D-7 | Frontend sent the current message inside `history` as well | Duplicate user turn in the prompt | Fixed client; server drops echoed turns |
| D-8 | History was pasted into the question text instead of sent as chat turns | Weaker multi-turn reasoning | Real multi-turn messages |
| D-9 | Crime topic existed but had no follow-ups, stats or documents; gas and roads had only a paragraph | Thin answers | New `crime.txt` and `gas_roads.txt` documents |
| D-10 | All top-k files were listed as sources, even unrelated ones | Misleading citations | Relative-score threshold, max 3 sources, readable names |
| D-11 | Greetings went through retrieval and showed "16% confidence" | Odd UX, wasted tokens | Small-talk fast path |
| D-12 | No input validation, rate limit or timeouts; errors returned HTTP 200 | Abuse risk, client could not tell errors apart | Validation, limiter, timeouts, correct status codes |
| D-13 | Raw Markdown shown (`**`, `|`) | Unreadable answers | marked + DOMPurify rendering |
| D-14 | Follow-up chip "Which hospital is nearest?" | Bot cannot know location | Rewritten, answerable follow-ups per topic |
| D-15 | Stray duplicate `index.html` / `style.css` at the root and an empty `report_final.docx` | Confusing repo | Removed |
| D-16 | Live evaluation: the model invented gas helplines ("SNGPL 1900, SSGC 1915"; the real number is 1199) | Dangerous misinformation | Groundedness guard on numbers + corrective retry |
| D-17 | Roman Urdu questions answered in Urdu script | Hard to read for the user | Explicit script-matching rule |
| D-18 | Off-topic answers listed unrelated sources; the garbage answer cited the Electricity Guide | Misleading citations | Topic-aware citation filter; no citations for off-topic |
| D-19 | Live evaluation: a burst of requests hit Groq's free-tier token limit and a follow-up letter returned 503 | Failed answers under load | One retry on an available backup model |
| D-20 | Roman Urdu questions ("bijli nahi hai") retrieved weakly (match 18%) and one answer sent an electricity problem to WASA | Wrong authority | Roman Urdu → English query expansion |
| D-21 | A multi-city water question cited only the Waste Management Guide (water.txt ranked 3rd) | Wrong citation | Topic boost in retrieval + on-topic citation fallback |

## 6. Known limitations

- The rate limiter is in-memory, so on serverless it applies per instance. A shared store (for example Upstash Redis) would make it global.
- The knowledge base is static text. Helpline numbers can change, so the UI asks users to verify numbers.
- Conversations are stored only in the user's browser.
