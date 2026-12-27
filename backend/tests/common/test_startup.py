"""Inicialização em processo separado, como o usuário roda."""

import os
import subprocess
import sys
from pathlib import Path


def run_python(*args: str, **env: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - comando fixo do próprio teste
        [sys.executable, *args],
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def test_invalid_setting_exits_with_code_1_without_showing_value() -> None:
    result = run_python("-m", "support_api", SUPPORT_RAG_TOP_K="98765")

    assert result.returncode == 1
    assert "SUPPORT_RAG_TOP_K" in result.stderr
    assert "98765" not in result.stdout + result.stderr


def test_invalid_knowledge_base_exits_with_one_line_and_code_1(tmp_path: Path) -> None:
    file = tmp_path / "troca.md"
    file.write_text("sem cabeçalho", encoding="utf-8")

    result = run_python("-m", "support_api", SUPPORT_RAG_KNOWLEDGE_BASE_PATH=str(tmp_path))

    assert result.returncode == 1
    assert result.stdout == ""
    [line] = result.stderr.splitlines()
    assert line.startswith(f"{file}: regra 1: ")


def test_env_file_not_in_utf8_exits_with_friendly_message(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_bytes("SUPPORT_OLLAMA_CHAT_MODEL=segredo-ção".encode("latin-1"))
    code = (
        "import sys\n"
        "from support_api.settings import Settings, load_settings\n"
        "Settings.model_config['env_file'] = sys.argv[1]\n"
        "load_settings()"
    )

    result = run_python("-c", code, str(env_file))

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == "O arquivo backend/.env não está em UTF-8. Salve-o em UTF-8.\n"


def test_langsmith_tracing_stays_off_when_enabled_in_terminal() -> None:
    code = (
        "import support_api.app\n"
        "from langsmith.utils import tracing_is_enabled\n"
        "from langchain_core.tracers.context import _tracing_v2_is_enabled\n"
        "print(tracing_is_enabled(), _tracing_v2_is_enabled())"
    )
    names = ("LANGSMITH_TRACING", "LANGSMITH_TRACING_V2", "LANGCHAIN_TRACING_V2")

    result = run_python("-c", code, **dict.fromkeys(names, "true"))

    assert result.stdout.split() == ["False", "False"], result.stderr


def test_env_file_is_read_from_backend_folder(tmp_path: Path) -> None:
    code = "from support_api.settings import Settings; print(Settings.model_config['env_file'])"

    result = subprocess.run(  # noqa: S603 - comando fixo do próprio teste
        [sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True, check=True
    )

    assert Path(result.stdout.strip()) == Path(__file__).parents[2] / ".env"
