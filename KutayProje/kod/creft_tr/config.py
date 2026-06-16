"""Yapilandirma: .env okunur, LLM saglayici ve parametreler buradan gelir."""
import os

try:
    from dotenv import load_dotenv
    from pathlib import Path
    # .env her zaman proje kökünden okunur (kod/creft_tr/config.py -> ../../.env)
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
except Exception:
    pass


def _get(key, default=None):
    return os.getenv(key, default)


# ============================================================================
# BASKA LLM KULLANMAK ICIN: burada KOD DEGISTIRMENE GEREK YOK.
# Sadece .env dosyasinda LLM_PROVIDER satirini degistir:
#   LLM_PROVIDER=anthropic   -> ANTHROPIC_API_KEY + ANTHROPIC_MODEL kullanilir
#   LLM_PROVIDER=openai      -> OPENAI_API_KEY + OPENAI_MODEL (+ OPENAI_BASE_URL)
#   LLM_PROVIDER=openrouter  -> OPENROUTER_API_KEY + OPENROUTER_MODEL (tek anahtarla Claude/GPT)
#   LLM_PROVIDER=ollama      -> yerel; OLLAMA_MODEL (anahtar gerekmez)
# Model degistirmek icin ilgili *_MODEL satirini guncelle.
# (Yeni bir saglayici EKLEMEK istersen: llm.py icine bir _yeni() fonksiyonu yazip
#  call_json() icindeki yonlendirmeye ekle.)
# ============================================================================
PROVIDER = _get("LLM_PROVIDER", "anthropic").lower()

ANTHROPIC_API_KEY = _get("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = _get("ANTHROPIC_MODEL", "claude-opus-4-8")

OPENAI_API_KEY = _get("OPENAI_API_KEY")
OPENAI_BASE_URL = _get("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = _get("OPENAI_MODEL", "gpt-4o")

OPENROUTER_API_KEY = _get("OPENROUTER_API_KEY")
OPENROUTER_MODEL = _get("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet")

OLLAMA_HOST = _get("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = _get("OLLAMA_MODEL", "qwen2.5:14b")

# Pipeline parametreleri
CHUNK_SIZE = int(_get("CREFT_CHUNK_SIZE", "12000"))
CHUNK_OVERLAP = int(_get("CREFT_CHUNK_OVERLAP", "1000"))
COOC_SEGMENT = int(_get("CREFT_COOC_SEGMENT", "512"))
EDGE_THRESHOLD = int(_get("CREFT_EDGE_THRESHOLD", "10"))
TOP_N_CHARACTERS = int(_get("CREFT_TOP_N", "40"))
TEMPERATURE = float(_get("CREFT_TEMPERATURE", "0.2"))
