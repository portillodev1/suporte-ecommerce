from pathlib import Path

import pytest

from support_api.settings import Settings, load_settings
from tests.conftest import make_settings

BACKEND = Path(__file__).parents[2]

# Tabela "Configuração por ambiente" do design.
DEFAULTS = {
    "environment": "development",
    "ollama_base_url": "http://localhost:11434/",
    "ollama_chat_model": "gemma4:12b",
    "ollama_embedding_model": "bge-m3",
    "ollama_context_length": "8192",
    "ollama_max_output_tokens": "400",
    "ollama_temperature": "0.1",
    "ollama_chat_timeout_seconds": "180",
    "ollama_embedding_timeout_seconds": "60",
    "ollama_retry_seconds": "10",
    "rag_knowledge_base_path": str(BACKEND.parent / "knowledge-base"),
    "rag_top_k": "4",
    "rag_min_score": "0.43",
    "rag_rewrite_timeout_seconds": "30",
    "chat_max_message_length": "1000",
    "chat_max_history_messages": "6",
    "chat_max_history_characters": "6000",
    "chat_max_request_bytes": "65536",
}
LIMITS = {
    "OLLAMA_CONTEXT_LENGTH": ("2048", "131072", "2047", "131073"),
    "OLLAMA_MAX_OUTPUT_TOKENS": ("32", "4096", "31", "4097"),
    "OLLAMA_TEMPERATURE": ("0", "2", "-0.1", "2.1"),
    "OLLAMA_CHAT_TIMEOUT_SECONDS": ("1", "600", "0", "601"),
    "OLLAMA_EMBEDDING_TIMEOUT_SECONDS": ("1", "600", "0", "601"),
    "OLLAMA_RETRY_SECONDS": ("1", "300", "0", "301"),
    "RAG_TOP_K": ("1", "20", "0", "21"),
    "RAG_MIN_SCORE": ("0", "1", "-0.1", "1.1"),
    "RAG_REWRITE_TIMEOUT_SECONDS": ("1", "600", "0", "601"),
    "CHAT_MAX_MESSAGE_LENGTH": ("1", "4000", "0", "4001"),
    "CHAT_MAX_HISTORY_MESSAGES": ("0", "50", "-1", "51"),
    "CHAT_MAX_HISTORY_CHARACTERS": ("0", "50000", "-1", "50001"),
    "CHAT_MAX_REQUEST_BYTES": ("1024", "1048576", "1023", "1048577"),
}


def as_text(settings: Settings) -> dict[str, str]:
    return {name: str(getattr(settings, name)) for name in Settings.model_fields}


def example_lines() -> list[str]:
    return (BACKEND / ".env.example").read_text(encoding="utf-8").splitlines()


def test_missing_variables_use_defaults() -> None:
    assert as_text(Settings(_env_file=None)) == DEFAULTS


def test_empty_variables_use_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in Settings.model_fields:
        monkeypatch.setenv(f"SUPPORT_{name.upper()}", "")

    assert as_text(Settings(_env_file=None)) == DEFAULTS


def test_copied_example_file_uses_defaults() -> None:
    assert as_text(Settings(_env_file=BACKEND / ".env.example")) == DEFAULTS


def test_example_file_has_every_name_and_no_value() -> None:
    expected = {f"SUPPORT_{name.upper()}=" for name in Settings.model_fields}

    lines = example_lines()

    assert set(lines) == expected
    assert len(lines) == len(expected)


@pytest.mark.parametrize("name", LIMITS)
def test_limits_are_inclusive(name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    for value in LIMITS[name][:2]:
        monkeypatch.setenv(f"SUPPORT_{name}", value)
        assert float(getattr(Settings(_env_file=None), name.lower())) == float(value)


INVALID = [
    *((name, value) for name, limits in LIMITS.items() for value in limits[2:]),
    ("ENVIRONMENT", "staging-xyz"),
    ("OLLAMA_BASE_URL", "ftp://segredo.example"),
    ("OLLAMA_CHAT_MODEL", "   "),
    ("OLLAMA_EMBEDDING_MODEL", "   "),
    ("RAG_KNOWLEDGE_BASE_PATH", "/pasta/que/nao/existe"),
    ("RAG_TOP_K", "quatro"),
    ("RAG_MIN_SCORE", "nan"),
]


@pytest.mark.parametrize(("name", "value"), INVALID)
def test_invalid_value_exits_citing_variable_without_value(
    name: str, value: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.setenv(f"SUPPORT_{name}", value)

    with pytest.raises(SystemExit) as error:
        load_settings()

    # sys.exit com texto encerra com código 1 e escreve o texto no stderr.
    assert error.value.code == (
        f"Configuração com valor inválido ou fora do limite: SUPPORT_{name}"
    )


def test_test_settings_do_not_point_to_real_ollama() -> None:
    assert make_settings().ollama_base_url.port != 11434
