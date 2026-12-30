
from langchain_community.vectorstores import FAISS

from core.embeddings import get_embeddings
from config import VECTOR_DIR


def create_vectorstore(documents):

    if not documents:
        raise ValueError(
            "No documents available for creating vector database."
        )

    embeddings = get_embeddings()

    vectorstore = FAISS.from_documents(
        documents,
        embeddings
    )

    vectorstore.save_local(str(VECTOR_DIR))

    return vectorstore


def load_vectorstore():

    index_file = VECTOR_DIR / "index.faiss"
    metadata_file = VECTOR_DIR / "index.pkl"

    if not index_file.exists() or not metadata_file.exists():
        return None

    embeddings = get_embeddings()

    vectorstore = FAISS.load_local(
        str(VECTOR_DIR),
        embeddings,
        allow_dangerous_deserialization=True
    )

    return vectorstore

