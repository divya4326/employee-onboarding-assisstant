
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

DOCUMENT_DIR = BASE_DIR / "documents"
VECTOR_DIR = BASE_DIR / "vectorstore"

DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)
VECTOR_DIR.mkdir(parents=True, exist_ok=True)

# GitHub configuration
GITHUB_REPO_URL = "https://github.com/clef/handbook.git"
GITHUB_BRANCH = "master"

# Google Gemini hosted LLM
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.8-flash"
)

# Hugging Face embeddings (unchanged)
EMBEDDING_MODEL = (
    "sentence-transformers/all-MiniLM-L6-v2"
)

# Text splitting
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

MAX_FILE_SIZE = 20 * 1024 * 1024
MAX_GITHUB_FILE_SIZE = 5 * 1024 * 1024
