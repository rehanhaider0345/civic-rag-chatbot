"""LLM answer generation with Groq."""
import logging
from functools import lru_cache

from groq import Groq

from config import (
    GROQ_API_KEY,
    LLM_MAX_TOKENS,
    LLM_TEMPERATURE,
    LLM_TIMEOUT_S,
    MODEL_FALLBACKS,
    MODEL_NAME,
    SOURCE_TITLES,
)

log = logging.getLogger(__name__)

_NON_CHAT = ("whisper", "tts", "guard", "embed", "playai", "orpheus", "distil")

BASE_PROMPT = """You are Civic AI, an assistant that helps citizens of Pakistan deal with civic problems: garbage and sanitation, water and drainage, electricity, gas, roads and streetlights, crime and police, and emergencies.

How to answer:
1. Ground your answer in the CONTEXT below, which comes from a curated civic knowledge base. Phone numbers, websites, office names and procedures must come from the CONTEXT. Never invent or guess a phone number, URL or fee. If a specific number is not in the CONTEXT, tell the user where to find it (for example the number printed on their bill, or the Pakistan Citizen Portal).
2. If the CONTEXT does not cover a civic question, say briefly that your knowledge base does not have specifics on it, then give careful general guidance and point to the Pakistan Citizen Portal (https://complaints.pakistan.gov.pk) or the relevant authority.
3. If someone may be in danger (fire, injury, gas leak, crime in progress, flooding), start with the emergency number and the immediate safety steps.
4. If the question is not about civic matters (for example coding, homework, sports or general trivia), reply in one or two friendly sentences that you only help with civic issues in Pakistan, and suggest what you can help with. Do not answer the off-topic question.
5. If the user's city matters and they have not said it, give the options for the major cities or ask which city they are in.
6. Reply in the user's language: English, Urdu script, or Roman Urdu, matching how they wrote.
7. Be concise and practical. Use short Markdown: a one-line summary, then numbered steps or bullets, and bold the key numbers. Use a table only when comparing several cities or authorities. No long introductions and no closing filler.
8. Use the earlier conversation to understand follow-ups like "this", "it" or "write a letter for this"."""


@lru_cache(maxsize=1)
def get_client():
    return Groq(api_key=GROQ_API_KEY, timeout=LLM_TIMEOUT_S, max_retries=1)


@lru_cache(maxsize=1)
def get_model():
    """Use MODEL_NAME if Groq still serves it, else the best available fallback."""
    try:
        available = [m.id for m in get_client().models.list().data]
    except Exception:
        log.warning("could not list Groq models; using %s", MODEL_NAME)
        return MODEL_NAME
    for name in [MODEL_NAME] + MODEL_FALLBACKS:
        if name in available:
            return name
    chat = [m for m in available if not any(x in m.lower() for x in _NON_CHAT)]
    return chat[0] if chat else MODEL_NAME


def source_titles(docs):
    """Unique, human-readable source names in rank order."""
    seen = []
    for d in docs:
        src = (d.metadata.get("source") or "").split("/")[-1].split("\\")[-1]
        title = SOURCE_TITLES.get(src, src)
        if title and title not in seen:
            seen.append(title)
    return seen


def build_messages(query, docs, topic_hint, history=None, task_prompt=None):
    context = "\n\n---\n\n".join(d.page_content for d in docs) or "(no relevant context found)"
    system = f"{BASE_PROMPT}\n\nTopic hint: {topic_hint}"
    if task_prompt:
        system += f"\n\nTASK:\n{task_prompt}"
    system += f"\n\nCONTEXT:\n{context}"

    messages = [{"role": "system", "content": system}]
    for m in history or []:
        messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": query})
    return messages


def generate_answer(query, docs, topic_hint, history=None, task_prompt=None):
    """Return {"answer", "ok"}. ok=False means the LLM call failed."""
    model = get_model()
    kwargs = dict(
        model=model,
        messages=build_messages(query, docs, topic_hint, history, task_prompt),
        max_tokens=LLM_MAX_TOKENS,
        temperature=LLM_TEMPERATURE,
    )
    if model.startswith("openai/gpt-oss"):
        kwargs["reasoning_effort"] = "low"   # faster answers; enough for this task

    try:
        response = get_client().chat.completions.create(**kwargs)
        answer = (response.choices[0].message.content or "").strip()
        if not answer:
            raise ValueError("empty completion")
        return {"answer": answer, "ok": True}
    except Exception:
        log.exception("LLM generation failed (model=%s)", model)
        return {
            "answer": ("⚠️ I couldn't reach the AI model just now. Please try again in a moment.\n\n"
                       "If this is an emergency, call **15** (Police) or **1122** (Rescue) right away."),
            "ok": False,
        }
