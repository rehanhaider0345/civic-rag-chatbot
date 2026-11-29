from functools import lru_cache

from groq import Groq
from config import GROQ_API_KEY, MODEL_NAME, MODEL_FALLBACKS

_NON_CHAT = ("whisper", "tts", "guard", "embed", "playai", "orpheus", "distil")


@lru_cache(maxsize=1)
def get_client():
    return Groq(api_key=GROQ_API_KEY)


@lru_cache(maxsize=1)
def get_model():
    """Use MODEL_NAME if Groq still serves it, else the best available fallback."""
    try:
        available = [m.id for m in get_client().models.list().data]
    except Exception:
        return MODEL_NAME
    for name in [MODEL_NAME] + MODEL_FALLBACKS:
        if name in available:
            return name
    chat = [m for m in available if not any(x in m.lower() for x in _NON_CHAT)]
    return chat[0] if chat else MODEL_NAME

def generate_answer(query, docs, system_prompt=None):
    try:
        if system_prompt is None:
            system_prompt = "You are a helpful civic assistant for Pakistani citizens. Answer questions using only the provided context."

        # Build context and collect sources
        context_parts = []
        sources = []

        for d in docs:
            context_parts.append(d.page_content)
            # Extract source filename if metadata exists
            source = d.metadata.get("source", None)
            if source:
                filename = source.split("/")[-1].split("\\")[-1]
                if filename not in sources:
                    sources.append(filename)

        context = "\n\n".join(context_parts)

        response = get_client().chat.completions.create(
            model=get_model(),
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nQuestion: {query}\n\nIf the context does not contain relevant information, say so clearly and provide general civic guidance."
                }
            ],
            max_tokens=2048,
            temperature=0.7
        )

        answer = response.choices[0].message.content
        return {"answer": answer, "sources": sources}

    except Exception as e:
        import traceback
        print("\n GENERATOR ERROR:")
        traceback.print_exc()
        return {"answer": "⚠️ The AI model is unavailable right now. Please try again shortly.", "sources": []}
