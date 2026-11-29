import logging
import os
import threading
import time
from collections import defaultdict, deque

from flask import Flask, jsonify, redirect, render_template, request, url_for

from config import GROQ_API_KEY, MAX_HISTORY_CHARS, MAX_MESSAGE_CHARS, RATE_LIMIT_PER_MIN
from rag.pipeline import run_pipeline

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("civic-ai")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024   # 64 KB request body limit
app.config["JSON_SORT_KEYS"] = False


# ---------------------------------------------------------------- rate limit
class RateLimiter:
    """Sliding-window limiter per client IP. In-memory, so on serverless it is
    per instance (best effort) - enough to stop casual abuse of the API key."""

    def __init__(self, limit, window_s=60):
        self.limit, self.window = limit, window_s
        self.hits = defaultdict(deque)
        self.lock = threading.Lock()

    def allow(self, key):
        now = time.monotonic()
        with self.lock:
            q = self.hits[key]
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False, int(self.window - (now - q[0])) + 1
            q.append(now)
            return True, 0


limiter = RateLimiter(RATE_LIMIT_PER_MIN)


def client_ip():
    fwd = request.headers.get("X-Forwarded-For", "")
    return fwd.split(",")[0].strip() if fwd else (request.remote_addr or "unknown")


# ---------------------------------------------------------------- helpers
def error(message, status, **extra):
    return jsonify({"error": message, **extra}), status


def validate_chat(data):
    """Return (message, history) or raise ValueError with a user-facing reason."""
    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object.")
    message = data.get("message")
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Please enter a message.")
    message = message.strip()
    if len(message) > MAX_MESSAGE_CHARS:
        raise ValueError(f"Message is too long (max {MAX_MESSAGE_CHARS} characters).")

    history = data.get("history", [])
    if not isinstance(history, list):
        raise ValueError("history must be a list.")
    clean = []
    for m in history[-20:]:
        if (isinstance(m, dict) and m.get("role") in ("user", "assistant")
                and isinstance(m.get("content"), str)):
            clean.append({"role": m["role"], "content": m["content"][:MAX_HISTORY_CHARS]})
    return message, clean


# ---------------------------------------------------------------- routes
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/favicon.ico")
def favicon():
    return redirect(url_for("static", filename="favicon.svg"), code=301)


@app.route("/get", methods=["POST"])
def chat():
    allowed, retry = limiter.allow(client_ip())
    if not allowed:
        return error("You're sending messages too quickly. Please wait a moment.", 429,
                     retry_after=retry)

    try:
        message, history = validate_chat(request.get_json(silent=True))
    except ValueError as e:
        return error(str(e), 400)

    started = time.perf_counter()
    try:
        result = run_pipeline(message, history=history)
    except Exception:
        log.exception("pipeline crashed")
        return error("Something went wrong while answering. Please try again.", 500)

    latency_ms = round((time.perf_counter() - started) * 1000)
    log.info("chat ok=%s intent=%s action=%s latency_ms=%d",
             result["ok"], result["intent"], result["is_action"], latency_ms)
    return jsonify({
        "response": result["answer"],
        "sources": result["sources"],
        "intent": result["intent"],
        "is_action": result["is_action"],
        "confidence": result["confidence"],
        "ok": result["ok"],
        "latency_ms": latency_ms,
    }), (200 if result["ok"] else 503)


@app.route("/health")
def health():
    """Liveness + dependency check without exposing secrets or spending tokens."""
    from rag.generator import get_model
    from rag.retriever import _load_index

    info = {"status": "ok", "groq_key_set": bool(GROQ_API_KEY)}
    try:
        _, chunks, *_ = _load_index()
        info["index_chunks"] = len(chunks)
    except Exception as e:
        info["status"], info["index_error"] = "degraded", type(e).__name__
    info["model"] = get_model() if GROQ_API_KEY else None
    if not GROQ_API_KEY:
        info["status"] = "degraded"
    return jsonify(info), (200 if info["status"] == "ok" else 503)


@app.errorhandler(413)
def too_large(_):
    return error("Request is too large.", 413)


@app.errorhandler(404)
def not_found(_):
    return error("Not found.", 404)


@app.errorhandler(405)
def bad_method(_):
    return error("Method not allowed.", 405)


@app.after_request
def security_headers(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    resp.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    resp.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; "
        "script-src 'self' https://cdn.jsdelivr.net https://unpkg.com; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; "
        "frame-ancestors 'none'; base-uri 'self'",
    )
    return resp


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
