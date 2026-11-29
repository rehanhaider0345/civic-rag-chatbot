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
MODEL_NAME = "llama-3.3-70b-versatile"
