import os

from dotenv import load_dotenv
load_dotenv()

GROQ_API_KEY= os.getenv("GROQ_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCUMENT_PATH = os.path.join(BASE_DIR, "data", "documents", "sample.txt")
VECTOR_DB_PATH = os.path.join(BASE_DIR, "data", "vector_db")

# Model config
MODEL_NAME = "llama-3.3-70b-versatile"
