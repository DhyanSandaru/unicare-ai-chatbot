from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
SOURCE_FILE = ROOT / "knowledge_base" / "sources.json"
PDF_MANIFEST = SOURCE_FILE.with_name("pdf_sources.json")
KDU = "General Sir John Kotelawala Defence University"
ONTOLOGY_FILE = ROOT / "ontology" / "student_support.ttl"
EMBED_MODEL = os.getenv("UNICARE_EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
LLM_MODEL = os.getenv("UNICARE_LLM_MODEL", "qwen2.5:3b")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
TOP_K = 5
