"""Fronteiras entre os módulos do back-end. A regra em texto está em rules/implementacao.md."""

import ast
from collections.abc import Iterator
from pathlib import Path

import pytest

import support_api

PACKAGE = "support_api"
ROOT = Path(support_api.__file__).parent

ALLOWED: dict[str, set[str]] = {
    "settings": set(),
    "ai": {"settings"},
    "context": {"ai", "common", "knowledge", "settings"},
    "common": {"context"},
    "knowledge": {"context"},
    "indexing": {"common", "context", "knowledge"},
    "retrieval": {"common", "context", "knowledge"},
    "chat": {"common", "context", "retrieval", "settings"},
}
# Montam a aplicação, por isso podem importar qualquer módulo.
COMPOSITION = {"__init__", "__main__", "app"}
# Dívida conhecida (L24 em docs/limites-conhecidos.md). Não acrescente outra.
EXCEPTIONS = {("retrieval.rewriter", "chat.history")}
OLLAMA_OWNER = "ai.providers"
OLLAMA_LIBRARIES = {"langchain_ollama", "ollama"}


def imported_names(source: str, module: str, *, is_package: bool = False) -> Iterator[str]:
    """Nomes completos importados, também dentro de funções e em imports relativos."""
    parents = [PACKAGE, *module.split(".")]
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                keep = len(parents) - node.level + is_package
                base = ".".join([*parents[:keep], *filter(None, [base])])
            yield from (f"{base}.{alias.name}" for alias in node.names)


def violations(source: str, module: str, *, is_package: bool = False) -> list[str]:
    owner = module.split(".")[0]
    found = []
    for name in imported_names(source, module, is_package=is_package):
        library, _, inside = name.partition(".")
        if library in OLLAMA_LIBRARIES and module != OLLAMA_OWNER:
            found.append(f"{module} importa {library}: só {OLLAMA_OWNER} pode.")
        if library != PACKAGE or owner in COMPOSITION:
            continue
        target = inside.split(".")[0]
        excepted = any(
            module == source_module and f"{inside}.".startswith(f"{target_module}.")
            for source_module, target_module in EXCEPTIONS
        )
        if target != owner and target not in ALLOWED.get(owner, set()) and not excepted:
            found.append(f"{module} importa {inside or PACKAGE}: veja rules/implementacao.md.")
    return found


def test_modules_respect_their_boundaries() -> None:
    files = sorted(ROOT.rglob("*.py"))
    assert files
    found = []
    for path in files:
        parts = path.relative_to(ROOT).with_suffix("").parts
        is_package = parts[-1] == "__init__" and len(parts) > 1
        module = ".".join(parts[:-1] if is_package else parts)
        found += violations(path.read_text(encoding="utf-8"), module, is_package=is_package)
    assert not found, "\n".join(found)


def test_every_module_has_a_rule() -> None:
    names = {path.stem for path in ROOT.iterdir() if path.is_dir() or path.suffix == ".py"}
    assert names - {"__pycache__"} == ALLOWED.keys() | COMPOSITION


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("knowledge.loader", "from support_api.chat.service import x"),
        ("knowledge.loader", "import support_api.chat.service"),
        ("knowledge.loader", "from support_api import chat"),
        ("knowledge.loader", "from ..chat import service"),
        ("settings", "from support_api.ai import providers"),
        ("chat.service", "def late():\n    from support_api.indexing import indexer"),
        ("retrieval.retriever", "from support_api.chat.history import x"),
        ("retrieval.rewriter", "from support_api.chat.service import x"),
        ("chat.service", "from langchain_ollama import ChatOllama"),
        ("app", "import ollama"),
        ("new_module", "from support_api.settings import Settings"),
    ],
)
def test_forbidden_import_is_reported(module: str, source: str) -> None:
    assert len(violations(source, module)) == 1


def test_relative_import_in_a_package_starts_at_the_package() -> None:
    assert violations("from . import history", "knowledge", is_package=True) == []
    assert len(violations("from .. import chat", "knowledge", is_package=True)) == 1


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("chat.service", "from support_api.retrieval.retriever import x"),
        ("chat.service", "from . import history"),
        ("retrieval.rewriter", "from support_api.chat.history import trim_history"),
        ("ai.providers", "from langchain_ollama import ChatOllama"),
        ("app", "from support_api.chat import router"),
        ("chat.service", "import asyncio"),
    ],
)
def test_allowed_import_is_not_reported(module: str, source: str) -> None:
    assert violations(source, module) == []
