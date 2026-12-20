"""Small typed configuration loader. Process environment overrides backend/.env."""
import os
from pathlib import Path
from pydantic import BaseModel, Field

class Settings(BaseModel):
    mongodb_uri: str = ''
    mongodb_db_name: str = 'docuvault'
    gemini_api_key: str = ''
    gemini_model: str = Field('', pattern=r'^[a-zA-Z0-9._-]*$')
    embedding_model: str = 'all-MiniLM-L6-v2'
    vector_index_name: str = 'document_vector_index'
    max_file_size_mb: int = Field(50, ge=1, le=200)
    rag_top_k: int = Field(5, ge=3, le=5)
    rag_context_token_budget: int = Field(2000, ge=256, le=8000)

def load_settings():
    values = {}
    env_file = Path(__file__).resolve().parents[1] / '.env'
    if env_file.exists():
        for line in env_file.read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line: continue
            key, value = line.split('=', 1)
            values[key.strip()] = value.strip().strip('\"\'')
    values.update(os.environ)
    return Settings(**{key: values[key.upper()] for key in Settings.model_fields if key.upper() in values})

settings = load_settings()
