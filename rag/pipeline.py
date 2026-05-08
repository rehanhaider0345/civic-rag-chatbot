from rag.retriever import get_docs
from rag.generator import generate_answer
from rag.intent import detect_intent, get_system_prompt
from rag.action_handler import is_action_request, get_action_prompt
import traceback

def run_pipeline(query, history=None):
    try:
        print("QUERY:", query)

        intent = detect_intent(query)
        print(f"INTENT: {intent}")

        # Action request (draft email/letter)
        if is_action_request(query):
            print("ACTION REQUEST DETECTED")
            system_prompt = get_action_prompt(intent)
            docs, confidence = get_docs(query)
            result = generate_answer(query, docs, system_prompt=system_prompt)
            result["intent"] = intent
            result["is_action"] = True
            result["confidence"] = confidence
            return result

        # Normal RAG flow
        system_prompt = get_system_prompt(intent)
        docs, confidence = get_docs(query)
        print(f"DOCS FOUND: {len(docs)}, CONFIDENCE: {confidence}%")

        if not docs:
            return {
                "answer": (
                    "I couldn't find specific information about that in my civic database.\n"
                    "For urgent civic issues in Pakistan, you can contact:\n"
                    "• Rescue 1122 (Emergency)\n"
                    "• Pak EPA: 051-9246896\n"
                    "• Pakistan Citizen Portal: https://complaints.pakistan.gov.pk\n"
                    "• Your local Municipal Corporation office"
                ),
                "sources": [],
                "intent": intent,
                "is_action": False,
                "confidence": 0
            }

        # Memory context
        if history:
            recent = history[-4:]
            memory_context = "\n".join(
                [f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}" for m in recent]
            )
            query = f"Previous conversation:\n{memory_context}\n\nCurrent question: {query}"

        result = generate_answer(query, docs, system_prompt=system_prompt)
        result["intent"] = intent
        result["is_action"] = False
        result["confidence"] = confidence

        print("ANSWER:", result["answer"])
        return result

    except Exception as e:
        print("\n FULL PIPELINE ERROR:")
        traceback.print_exc()
        return {
            "answer": "System error while processing your request.",
            "sources": [],
            "intent": "general",
            "is_action": False,
            "confidence": 0
        }