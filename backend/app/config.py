import os
from pathlib import Path
from dataclasses import dataclass

def load_dotenv():
    """Load a local .env without exposing secrets to the frontend."""
    config_path = Path(__file__).resolve()
    # config.py lives in backend/app. Keep these paths valid in both the
    # source checkout and the smaller /app/app layout used by the Docker image.
    locations = (
        Path.cwd() / ".env",
        config_path.parents[1] / ".env",  # backend/.env in the source checkout
        config_path.parents[2] / ".env",  # repository root .env, when present
    )
    for location in locations:
        if not location.exists(): continue
        for raw in location.read_text().splitlines():
            line=raw.strip()
            if not line or line.startswith("#") or "=" not in line: continue
            key,value=line.split("=",1)
            os.environ.setdefault(key.strip(),value.strip().strip('"').strip("'"))
        break

load_dotenv()

@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "greenllm.db")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "")
    openrouter_model: str = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    grid_intensity: float = float(os.getenv("GRID_INTENSITY_G_PER_KWH", "442"))

settings = Settings()
