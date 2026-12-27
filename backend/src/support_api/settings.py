"""Configuração por variáveis de ambiente com prefixo SUPPORT_."""

import sys
from pathlib import Path
from typing import Annotated, Literal

from pydantic import AnyHttpUrl, DirectoryPath, Field, StringConstraints, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_PREFIX = "SUPPORT_"
_BACKEND_DIR = Path(__file__).resolve().parents[2]

ModelName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix=_ENV_PREFIX,
        env_file=_BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        # A pasta padrão da base é conferida pelo leitor, que dá um erro mais claro.
        validate_default=False,
    )

    environment: Literal["development", "production"] = "development"

    ollama_base_url: AnyHttpUrl = AnyHttpUrl("http://localhost:11434")
    ollama_chat_model: ModelName = "gemma4:12b"
    ollama_embedding_model: ModelName = "bge-m3"
    ollama_context_length: int = Field(default=8192, ge=2048, le=131072)
    ollama_max_output_tokens: int = Field(default=400, ge=32, le=4096)
    ollama_temperature: float = Field(default=0.1, ge=0, le=2, allow_inf_nan=False)
    ollama_chat_timeout_seconds: int = Field(default=180, ge=1, le=600)
    ollama_embedding_timeout_seconds: int = Field(default=60, ge=1, le=600)
    ollama_retry_seconds: int = Field(default=10, ge=1, le=300)

    rag_knowledge_base_path: DirectoryPath = _BACKEND_DIR.parent / "knowledge-base"
    rag_top_k: int = Field(default=4, ge=1, le=20)
    rag_min_score: float = Field(default=0.45, ge=0, le=1, allow_inf_nan=False)
    rag_rewrite_timeout_seconds: int = Field(default=30, ge=1, le=600)

    chat_max_message_length: int = Field(default=1000, ge=1, le=4000)
    chat_max_history_messages: int = Field(default=6, ge=0, le=50)
    chat_max_history_characters: int = Field(default=6000, ge=0, le=50000)
    chat_max_request_bytes: int = Field(default=65536, ge=1024, le=1048576)


def load_settings() -> Settings:
    """Lê a configuração ou encerra com código 1, citando as variáveis sem mostrar os valores."""
    try:
        return Settings()
    except UnicodeDecodeError:
        sys.exit("O arquivo backend/.env não está em UTF-8. Salve-o em UTF-8.")
    except ValidationError as error:
        names = sorted({f"{_ENV_PREFIX}{str(item['loc'][0]).upper()}" for item in error.errors()})
    sys.exit("Configuração com valor inválido ou fora do limite: " + ", ".join(names))
