import os
from dotenv import load_dotenv

# Load .env explicitly
load_dotenv()

class Config:
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    
    # Fail fast if Gemini API key is missing
    if not GEMINI_API_KEY:
        raise ValueError("FATAL: GEMINI_API_KEY is missing. Please set it in the .env file.")
    
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    DATA_DIR = os.getenv("DATA_DIR", "data")
    VECTOR_DB_PATH = os.getenv("VECTOR_DB_PATH", "data/vectors/faiss_index")
    MODEL_NAME = os.getenv("MODEL_NAME", "gemini-1.5-flash")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    
    # Variables for ingestion control
    INGEST_INTERVAL_HOURS = int(os.getenv("INGEST_INTERVAL_HOURS", 12))
    DOMAIN_RESTRICTION = os.getenv("DOMAIN_RESTRICTION", "pharma")
    LAST_INGEST_FILE = os.path.join(DATA_DIR, "last_ingest.txt")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY", "f0db9525dc0a4cc785aa352694636d4f")

    @classmethod
    def validate(cls):
        pass

config = Config()
