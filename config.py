import os

from dotenv import load_dotenv
load_dotenv()

GROQ_API_KEY = (os.getenv("GROQ_API_KEY") or "").strip().strip('"').strip("'") or None

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCUMENTS_DIR = os.path.join(BASE_DIR, "data", "documents")
INDEX_DIR = os.path.join(BASE_DIR, "data", "index")
EMBED_MODEL_PATH = os.path.join(BASE_DIR, "models", "potion-base-8M")

# Model config
# Override with the GROQ_MODEL env var. If the model is retired, the generator
# falls back to the first available model in MODEL_FALLBACKS (or any chat model).
MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
MODEL_FALLBACKS = [
    "openai/gpt-oss-120b",
    "llama-3.3-70b-versatile",
    "meta-llama/llama-4-maverick-17b-128e-instruct",
    "openai/gpt-oss-20b",
    "llama-3.1-8b-instant",
]
