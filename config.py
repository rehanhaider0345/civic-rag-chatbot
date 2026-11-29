import os

from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = (os.getenv("GROQ_API_KEY") or "").strip().strip('"').strip("'") or None

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCUMENTS_DIR = os.path.join(BASE_DIR, "data", "documents")
INDEX_DIR = os.path.join(BASE_DIR, "data", "index")
EMBED_MODEL_PATH = os.path.join(BASE_DIR, "models", "potion-base-8M")

# LLM. Override with the GROQ_MODEL env var. If the model is retired, the
# generator falls back to the first available model in MODEL_FALLBACKS.
MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
MODEL_FALLBACKS = [
    "openai/gpt-oss-120b",
    "llama-3.3-70b-versatile",
    "meta-llama/llama-4-maverick-17b-128e-instruct",
    "openai/gpt-oss-20b",
    "llama-3.1-8b-instant",
]
# Used for a single retry when the primary model is rate-limited or erroring:
# the first available model in MODEL_FALLBACKS other than the primary.
LLM_TEMPERATURE = 0.3
LLM_MAX_TOKENS = 2048
LLM_TIMEOUT_S = 25

# Retrieval
TOP_K = 5
TOPIC_BOOST = 0.1               # added to the score of chunks whose document matches the detected topic
MIN_SOURCE_SCORE_RATIO = 0.8    # cite a document only if it scores >= 80% of the best chunk
MAX_SOURCES = 3

# API limits
MAX_MESSAGE_CHARS = 1000
MAX_HISTORY_TURNS = 6           # messages of prior conversation sent to the LLM
MAX_HISTORY_CHARS = 2000        # per message
RATE_LIMIT_PER_MIN = int(os.getenv("RATE_LIMIT_PER_MIN", "20"))

# Topics each knowledge-base file covers (used to keep citations on-topic)
SOURCE_TOPICS = {
    "crime.txt": {"crime", "emergency"},
    "electricity.txt": {"electricity"},
    "emergency.txt": {"emergency", "crime"},
    "garbage.txt": {"garbage"},
    "gas_roads.txt": {"gas", "roads"},
    "general.txt": {"garbage", "water", "electricity", "gas", "roads", "crime", "emergency", "general"},
    "water.txt": {"water"},
}
MIN_CONFIDENCE_TO_CITE = 50     # below this, a "general" question is treated as off-topic: no citations

# Human-readable names for knowledge-base files
SOURCE_TITLES = {
    "crime.txt": "Crime & Police Guide",
    "electricity.txt": "Electricity Guide",
    "emergency.txt": "Emergency Services Guide",
    "garbage.txt": "Waste Management Guide",
    "gas_roads.txt": "Gas, Roads & Streetlights Guide",
    "general.txt": "General Civic Guidelines",
    "water.txt": "Water & Drainage Guide",
}
