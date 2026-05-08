from flask import Flask, render_template, request, jsonify
from rag.pipeline import run_pipeline
import os

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/get", methods=["POST"])
def chat():
    try:
        data = request.json
        user_input = data.get("message", "").strip()
        history = data.get("history", [])

        if not user_input:
            return jsonify({
                "response": "Please enter a valid message.",
                "sources": [], "intent": "general",
                "is_action": False, "confidence": 0
            })

        result = run_pipeline(user_input, history=history)

        return jsonify({
            "response": result.get("answer", "I couldn't generate a response."),
            "sources": result.get("sources", []),
            "intent": result.get("intent", "general"),
            "is_action": result.get("is_action", False),
            "confidence": result.get("confidence", 0)
        })

    except Exception as e:
        print("ERROR:", e)
        return jsonify({
            "response": "⚠️ Sorry, I'm having trouble processing your request right now.",
            "sources": [], "intent": "general",
            "is_action": False, "confidence": 0
        })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
