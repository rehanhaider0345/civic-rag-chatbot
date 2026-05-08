from groq import Groq
from config import GROQ_API_KEY

client = Groq(api_key=GROQ_API_KEY)
genai.configure(api_key=GOOGLE_API_KEY)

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

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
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
            max_tokens=1024,
            temperature=0.7
        )

        answer = response.choices[0].message.content
        return {"answer": answer, "sources": sources}

    except Exception as e:
        import traceback
        print("\n GENERATOR ERROR:")
        traceback.print_exc()
        return {"answer": "GENERATOR FAILED", "sources": []}
