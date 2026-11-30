import os
from dotenv import load_dotenv
from google.genai.errors import ServerError
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

load_dotenv()

def _get_llms():
    if os.getenv("LLM_PROVIDER") == "ollama":
        from llama_index.llms.ollama import Ollama
        return [Ollama(model=os.getenv("OLLAMA_MODEL"), request_timeout=300)]
    from llama_index.llms.google_genai import GoogleGenAI
    models = [os.getenv("GEMINI_MODEL")]
    models += [m.strip() for m in os.getenv("GEMINI_FALLBACK_MODELS", "").split(",") if m.strip()]
    return [GoogleGenAI(model=m, api_key=os.getenv("GOOGLE_API_KEY")) for m in models]

LLMS = _get_llms()

def predict(output_cls, prompt, **kwargs):
    """Probiert die Modelle der Reihe nach, falls eines überlastet ist (503)."""
    last_error = None
    for llm in LLMS:
        try:
            return llm.structured_predict(output_cls, prompt, **kwargs)
        except ServerError as e:
            print(f"[LLM] {getattr(llm, 'model', llm)} nicht verfügbar ({e.code}), nächstes Modell …")
            last_error = e
    raise last_error

EMBED = HuggingFaceEmbedding(model_name="BAAI/bge-m3")