import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_community.document_loaders import TextLoader, DirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from config import VECTOR_DB_PATH
from rag.embeddings import get_embeddings

DOCUMENTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "documents")

def create_vector_db():
    # Load ALL .txt files from the documents folder
    loader = DirectoryLoader(DOCUMENTS_DIR, glob="**/*.txt", loader_cls=TextLoader)
    documents = loader.load()

    print(f"Loaded {len(documents)} documents:")
    for doc in documents:
        print(" -", doc.metadata.get("source", "unknown"))

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=300,
        chunk_overlap=80,
        separators=["\n\n", "\n", ".", " "]
    )
    docs = splitter.split_documents(documents)
    print(f"Split into {len(docs)} chunks")

    embeddings = get_embeddings()
    db = FAISS.from_documents(docs, embeddings)
    db.save_local(VECTOR_DB_PATH)

    print("Vector DB created successfully!")

if __name__ == "__main__":
    create_vector_db()