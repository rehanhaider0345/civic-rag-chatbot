from langchain_community.vectorstores import FAISS
from config import VECTOR_DB_PATH
from rag.embeddings import get_embeddings
import math

def get_docs(query, k=5):
    embeddings = get_embeddings()
    db = FAISS.load_local(
        VECTOR_DB_PATH,
        embeddings,
        allow_dangerous_deserialization=True
    )

    results = db.similarity_search_with_score(query, k=k)

    if not results:
        return [], 0

    docs = [r[0] for r in results]
    scores = [r[1] for r in results]  # L2 distances, typically 0.0 – 2.0

    # Print raw scores so we can see what FAISS is returning
    print("RAW FAISS SCORES:", scores)

    # Robust conversion: use exponential decay
    # score=0 → 100%, score=1 → ~61%, score=2 → ~37%
    best_score = scores[0]
    confidence = round(math.exp(-best_score * 0.8) * 100)
    confidence = max(0, min(100, confidence))

    print(f"CONFIDENCE: {confidence}%")

    return docs, confidence