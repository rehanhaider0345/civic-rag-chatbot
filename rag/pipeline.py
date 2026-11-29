"""End-to-end RAG pipeline: small talk -> intent -> retrieval -> generation."""
import logging
import re

from config import (
    MAX_HISTORY_TURNS,
    MAX_SOURCES,
    MIN_CONFIDENCE_TO_CITE,
    MIN_SOURCE_SCORE_RATIO,
    SOURCE_TOPICS,
)
from rag.action_handler import get_action_prompt, is_action_request
from rag.generator import generate_answer, source_titles
from rag.intent import detect_intent, detect_smalltalk, get_system_prompt
from rag.retriever import get_docs

log = logging.getLogger(__name__)

SMALLTALK_REPLIES = {
    "greeting": ("Assalam-o-Alaikum! 👋 I'm **Civic AI**, your assistant for civic issues in Pakistan.\n\n"
                 "Tell me what's wrong, for example *\"garbage hasn't been collected in my street\"* or "
                 "*\"my electricity has been out since morning\"*, and I'll tell you who to contact and what to do. "
                 "I can also draft a formal complaint letter for you."),
    "thanks": "You're welcome! If anything else comes up, from water and power to garbage or safety, just ask. 🙏",
    "bye": "Allah Hafiz! Stay safe, and remember: **15** for Police and **1122** for Rescue.",
    "about": ("I'm **Civic AI**. I help citizens of Pakistan with:\n\n"
              "- 🗑️ **Garbage & sanitation**: who to report to and how\n"
              "- 💧 **Water & drainage**: leaks, shortages, sewerage\n"
              "- ⚡ **Electricity**: outages, billing, hazards\n"
              "- 🔥 **Gas**: leaks, low pressure, billing\n"
              "- 🛣️ **Roads & streetlights**\n"
              "- 🚓 **Crime & police**: FIRs, harassment, cyber crime\n"
              "- 🚨 **Emergencies**: the right helpline, fast\n\n"
              "I can also **draft complaint letters and emails** to the right authority. What do you need help with?"),
}

_FOLLOWUP_REF = re.compile(r"\b(this|that|it|them|these|those|above|same|iss|uske|iske|yeh|ye)\b")


def _clean_history(history):
    """Keep the last few well-formed user/assistant turns."""
    cleaned = [m for m in (history or [])
               if isinstance(m, dict) and m.get("role") in ("user", "assistant")
               and isinstance(m.get("content"), str) and m["content"].strip()]
    return cleaned[-MAX_HISTORY_TURNS:]


def _drop_echo(history, query):
    """Older clients append the current message to history; don't send it twice."""
    if history and history[-1]["role"] == "user" and history[-1]["content"].strip() == query.strip():
        return history[:-1]
    return history


def _resolve_topic(query, history):
    """Intent of the query, falling back to the most recent user turn that had one."""
    intent = detect_intent(query)
    if intent != "general":
        return intent
    for m in reversed(history):
        if m["role"] == "user":
            prev = detect_intent(m["content"])
            if prev != "general":
                return prev
    return "general"


def _retrieval_query(query, history, inherited):
    """Short or referential follow-ups ("write a letter for this") are expanded
    with the previous user question so retrieval finds the right documents."""
    if not history:
        return query
    is_followup = inherited or len(query.split()) <= 6 or _FOLLOWUP_REF.search(query.lower())
    if not is_followup:
        return query
    last_user = next((m["content"] for m in reversed(history) if m["role"] == "user"), "")
    return f"{last_user}\n{query}" if last_user else query


def _citations(docs, intent, confidence):
    """Cite only documents that are close to the best match and on the detected topic."""
    if not docs or (intent == "general" and confidence < MIN_CONFIDENCE_TO_CITE):
        return []
    best = docs[0].metadata.get("score", 0)
    strong = [d for d in docs if d.metadata.get("score", 0) >= best * MIN_SOURCE_SCORE_RATIO]
    if intent == "general":
        return strong
    def topical(d):
        return intent in SOURCE_TOPICS.get(d.metadata.get("source"), {intent})
    on_topic = [d for d in strong if topical(d)]
    if not on_topic:
        # No strong match is on-topic: cite the best on-topic document that was retrieved, if any
        on_topic = [d for d in docs if topical(d)][:1]
    return on_topic or strong[:1]


def run_pipeline(query, history=None):
    history = _drop_echo(_clean_history(history), query)

    kind = detect_smalltalk(query)
    if kind:
        return {"answer": SMALLTALK_REPLIES[kind], "sources": [], "intent": "general",
                "is_action": False, "confidence": None, "ok": True}

    own_intent = detect_intent(query)
    intent = _resolve_topic(query, history)
    inherited = own_intent == "general" and intent != "general"
    is_action = is_action_request(query)

    docs, confidence = get_docs(_retrieval_query(query, history, inherited), intent=intent)
    log.info("intent=%s inherited=%s action=%s docs=%d confidence=%s",
             intent, inherited, is_action, len(docs), confidence)

    cited = _citations(docs, intent, confidence)

    result = generate_answer(
        query, docs, get_system_prompt(intent), history=history,
        task_prompt=get_action_prompt(intent) if is_action else None,
    )
    return {
        "answer": result["answer"],
        "sources": source_titles(cited)[:MAX_SOURCES] if result["ok"] else [],
        "intent": intent,
        "is_action": is_action and result["ok"],
        "confidence": confidence if result["ok"] else None,
        "ok": result["ok"],
    }
