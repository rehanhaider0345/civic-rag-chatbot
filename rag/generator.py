"""LLM answer generation with Groq, plus a groundedness guard for phone numbers."""
import logging
import re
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
   Other government services (passports, CNIC, taxes, licences) are related but not covered: say so in one sentence and point to the Pakistan Citizen Portal. Do not guess office names, websites or numbers for them.
5. If the user's city matters and they have not said it, give the options for the major cities or ask which city they are in.
6. Reply in the same language and script the user wrote in. English gets English. Urdu script gets Urdu script. Roman Urdu (Urdu written in Latin letters, like "bijli nahi hai") gets Roman Urdu in Latin letters, never Urdu script.
7. Be concise and practical. Use short Markdown: a one-line summary, then numbered steps or bullets, and bold the key numbers. Use a table only when comparing several cities or authorities. No long introductions and no closing filler.
8. Use the earlier conversation to understand follow-ups like "this", "it" or "write a letter for this"."""


@lru_cache(maxsize=1)
def get_client():
    return Groq(api_key=GROQ_API_KEY, timeout=LLM_TIMEOUT_S, max_retries=1)


@lru_cache(maxsize=1)
def available_models():
    try:
        return tuple(m.id for m in get_client().models.list().data)
    except Exception:
        log.warning("could not list Groq models")
        return ()


@lru_cache(maxsize=1)
def get_backup_model():
    """First available fallback that differs from the primary model, or None."""
    primary, available = get_model(), available_models()
    for name in MODEL_FALLBACKS:
        if name != primary and (not available or name in available):
            return name
    return None


@lru_cache(maxsize=1)
def get_model():
    """Use MODEL_NAME if Groq still serves it, else the best available fallback."""
    available = available_models()
    if not available:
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


# Phone-number-like tokens: 3+ digits, optionally split by dashes/spaces (incl. unicode dashes).
_NUM = re.compile(r"(?<![\w])\+?\d[\d\-\u2010-\u2015 ]*\d(?![\w])")
_UNIT_AFTER = re.compile(r"^\s*(%|percent|hours?|hrs?|days?|minutes?|mins?|weeks?|months?|years?|km|kg|"
                         r"working|rupees|rs|pkr|units?|kwh|ghant\w*|din)\b", re.I)
_UNIT_BEFORE = re.compile(r"(rs\.?|pkr|section|article|act|ordinance)\s*$", re.I)


def _digits(s):
    return re.sub(r"\D", "", s)


def ungrounded_numbers(answer, context, query=""):
    """Numbers in the answer that look like helplines but are not in the context or the query."""
    known = {_digits(m.group()) for m in _NUM.finditer(context + "\n" + query)}
    bad = []
    for m in _NUM.finditer(answer):
        d = _digits(m.group())
        if len(d) < 3:
            continue
        if len(d) == 4 and 1947 <= int(d) <= 2035:      # years
            continue
        if _UNIT_AFTER.match(answer[m.end():m.end() + 12]) or _UNIT_BEFORE.search(answer[max(0, m.start() - 10):m.start()]):
            continue
        if not any(d in k for k in known):
            bad.append(m.group().strip())
    return list(dict.fromkeys(bad))


def _call(kwargs):
    response = get_client().chat.completions.create(**kwargs)
    answer = (response.choices[0].message.content or "").strip()
    if not answer:
        raise ValueError("empty completion")
    return answer


def _complete(kwargs):
    """Call the primary model; on rate limits, timeouts or server errors, retry once on a
    lighter backup model (it has its own quota on Groq's free tier)."""
    try:
        return _call(kwargs)
    except Exception as e:
        backup = get_backup_model()
        if not backup or backup == kwargs["model"]:
            raise
        log.warning("primary model failed (%s); falling back to %s", type(e).__name__, backup)
        retry = {k: v for k, v in kwargs.items() if k != "reasoning_effort"}
        retry["model"] = backup
        return _call(retry)


def generate_answer(query, docs, topic_hint, history=None, task_prompt=None):
    """Return {"answer", "ok", "grounded"}. ok=False means the LLM call failed."""
    model = get_model()
    messages = build_messages(query, docs, topic_hint, history, task_prompt)
    kwargs = dict(model=model, messages=messages, max_tokens=LLM_MAX_TOKENS, temperature=LLM_TEMPERATURE)
    if model.startswith("openai/gpt-oss"):
        kwargs["reasoning_effort"] = "low"   # faster answers; enough for this task
    context = "\n".join(d.page_content for d in docs)

    try:
        answer = _complete(kwargs)
        bad = ungrounded_numbers(answer, context, query)
        if bad:
            # One corrective retry: tell the model exactly which numbers are unsupported.
            log.warning("ungrounded numbers %s; retrying", bad)
            retry = dict(kwargs, temperature=0, messages=messages + [
                {"role": "assistant", "content": answer},
                {"role": "user", "content": (
                    f"These numbers are not in the CONTEXT and may be wrong: {', '.join(bad)}. "
                    "Rewrite your previous answer without them. Use only numbers that appear in the CONTEXT; "
                    "where a number is missing, tell me where to find it instead. Output only the rewritten answer.")},
            ])
            answer = _complete(retry)
            bad = ungrounded_numbers(answer, context, query)
            if bad:
                log.warning("still ungrounded after retry: %s", bad)
                answer += ("\n\n> ⚠️ I couldn't verify these numbers against my knowledge base: "
                           + ", ".join(bad) + ". Please confirm them on the official website or your bill.")
        return {"answer": answer, "ok": True, "grounded": not bad}
    except Exception:
        log.exception("LLM generation failed (model=%s)", model)
        return {
            "answer": ("⚠️ I couldn't reach the AI model just now. Please try again in a moment.\n\n"
                       "If this is an emergency, call **15** (Police) or **1122** (Rescue) right away."),
            "ok": False,
            "grounded": True,
        }
