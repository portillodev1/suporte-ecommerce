"""Regras de formato da base, com arquivos criados no próprio teste."""

from pathlib import Path

import pytest

from support_api.knowledge.loader import KnowledgeBaseError, load_knowledge_base
from support_api.knowledge.models import FaqItem, KnowledgeChunk
from tests.conftest import MakeApp, make_settings

HEADER = "---\nid: troca\ntitulo: Troca: regras\ncategoria: Trocas\n---\n"
NOTICE = "\n> Conteúdo fictício, criado para demonstração.\n"
SECTION = "\n## Prazo\n\nAté **30 dias**.\n"
FAQ_TITLE = "\n## Perguntas frequentes\n"
QUESTION = "\n### Posso trocar?\n\nSim, em até\n30 dias.\n"
VALID = HEADER + NOTICE + SECTION + FAQ_TITLE + QUESTION


def write(folder: Path, content: str, name: str = "troca") -> Path:
    file = folder / f"{name}.md"
    file.write_text(content, encoding="utf-8")
    return file


def test_document_becomes_one_chunk_per_section_and_faq(tmp_path: Path) -> None:
    write(tmp_path, VALID)

    base = load_knowledge_base(tmp_path)

    title = "Troca: regras"
    assert base.chunks == (
        KnowledgeChunk("troca#1", "troca", title, "Prazo", f"{title} - Prazo\nAté **30 dias**."),
        KnowledgeChunk(
            "troca#2",
            "troca",
            title,
            "Perguntas frequentes",
            f"{title} - Perguntas frequentes\n### Posso trocar?\n\nSim, em até\n30 dias.",
        ),
    )
    assert base.faq == (
        FaqItem("troca-1", "Trocas", "Posso trocar?", "Sim, em até 30 dias.", "troca", title),
    )


def test_documents_follow_design_order(tmp_path: Path) -> None:
    for name in ("canais-horarios", "devolucao", "troca", "cupons"):
        write(tmp_path, VALID.replace("id: troca", f"id: {name}"), name)

    base = load_knowledge_base(tmp_path)

    expected = ["devolucao", "troca", "cupons", "canais-horarios"]
    assert [item.document_id for item in base.faq] == expected
    assert [chunk.document_id for chunk in base.chunks][::2] == expected


def test_limits_are_inclusive(tmp_path: Path) -> None:
    section = f"\n## Prazo\n\n{'a' * 1500}\n"
    questions = f"\n### Pode?\n\n{'b' * 500}\n" + QUESTION * 3
    write(tmp_path, HEADER + NOTICE + section + FAQ_TITLE + questions)

    base = load_knowledge_base(tmp_path)

    assert base.chunks[0].text.endswith("\n" + "a" * 1500)
    assert [item.id for item in base.faq] == ["troca-1", "troca-2", "troca-3", "troca-4"]
    assert base.faq[0].answer == "b" * 500


def faq_answer(answer: str) -> str:
    return HEADER + NOTICE + SECTION + FAQ_TITLE + f"\n### Posso trocar?\n\n{answer}\n"


@pytest.mark.parametrize(
    ("rule", "content"),
    [
        pytest.param(1, "\n" + VALID, id="first-line"),
        pytest.param(1, "", id="empty-file"),
        pytest.param(1, VALID.replace("categoria: Trocas\n", ""), id="missing-key"),
        pytest.param(1, VALID.replace("categoria: Trocas", "categoria: "), id="empty-value"),
        pytest.param(1, VALID.replace("categoria:", "grupo:"), id="unknown-key"),
        pytest.param(1, VALID.replace("categoria: Trocas", "id: troca"), id="repeated-key"),
        pytest.param(1, VALID.replace("Trocas\n", "Trocas\nautor: Ana\n"), id="extra-key"),
        pytest.param(1, VALID.replace("Trocas\n---", "Trocas"), id="header-not-closed"),
        pytest.param(1, VALID.replace("categoria: Trocas", "categoria=Trocas"), id="separator"),
        pytest.param(1, VALID.replace("categoria: Trocas", "categoria:Trocas"), id="no-space"),
        pytest.param(1, VALID.replace("Troca: regras", '"Troca"'), id="quotes"),
        pytest.param(2, VALID.replace("id: troca", "id: Troca"), id="id-uppercase"),
        pytest.param(2, VALID.replace("id: troca", "id: outra"), id="id-not-file-name"),
        pytest.param(3, HEADER + SECTION + FAQ_TITLE + QUESTION, id="no-notice"),
        pytest.param(3, HEADER + SECTION + NOTICE + FAQ_TITLE + QUESTION, id="notice-too-late"),
        pytest.param(4, HEADER + NOTICE, id="no-section"),
        pytest.param(4, VALID.replace("## Prazo", "## "), id="section-without-title"),
        pytest.param(4, VALID.replace("Até **30 dias**.", ""), id="section-without-body"),
        pytest.param(4, VALID.replace("Até **30 dias**.", "a" * 1501), id="section-too-long"),
        pytest.param(5, HEADER + NOTICE + SECTION, id="no-faq"),
        pytest.param(5, VALID + FAQ_TITLE + QUESTION, id="two-faqs"),
        pytest.param(5, HEADER + NOTICE + FAQ_TITLE + QUESTION + SECTION, id="faq-not-last"),
        pytest.param(5, HEADER + NOTICE + SECTION + FAQ_TITLE + "\nTexto.\n", id="no-question"),
        pytest.param(5, VALID.replace(FAQ_TITLE, FAQ_TITLE + "\nTexto.\n"), id="text-before"),
        pytest.param(5, VALID + QUESTION * 4, id="five-questions"),
        pytest.param(5, VALID.replace("trocar?", "trocar"), id="no-question-mark"),
        pytest.param(5, VALID.replace("Posso trocar?", "?"), id="question-too-short"),
        pytest.param(5, VALID + "\n### E agora?\n", id="no-answer"),
        pytest.param(6, faq_answer("a" * 501), id="answer-too-long"),
        pytest.param(6, faq_answer("Em **30 dias**."), id="bold"),
        pytest.param(6, faq_answer("Em _30 dias_."), id="italic"),
        pytest.param(6, faq_answer("Em ~~30 dias~~."), id="strikethrough"),
        pytest.param(6, faq_answer("Um.\n\n---\n\nDois."), id="horizontal-rule"),
        pytest.param(6, faq_answer("Use `CUPOM`."), id="code"),
        pytest.param(6, faq_answer("Veja [aqui](http://a.example)."), id="link"),
        pytest.param(6, faq_answer("Veja:\n\n- um\n- dois"), id="list"),
        pytest.param(6, faq_answer("1. um\n2. dois"), id="numbered-list"),
        pytest.param(6, faq_answer("#### Título\n\nTexto."), id="heading"),
        pytest.param(6, faq_answer("> Citação."), id="quote"),
        pytest.param(6, faq_answer("Em <b>30 dias</b>."), id="html"),
        pytest.param(6, faq_answer("Sim. <!-- nota -->"), id="html-comment"),
    ],
)
def test_invalid_document_error_names_file_and_rule(
    tmp_path: Path, rule: int, content: str
) -> None:
    file = write(tmp_path, content)

    with pytest.raises(KnowledgeBaseError) as error:
        load_knowledge_base(tmp_path)

    assert str(error.value).startswith(f"{file}: regra {rule}: ")


@pytest.mark.parametrize("name", ["Troca", "troca_1", "troca--1", "-troca", "troca 1"])
def test_invalid_id_is_rejected_even_when_equal_to_file_name(tmp_path: Path, name: str) -> None:
    file = write(tmp_path, VALID.replace("id: troca", f"id: {name}"), name)

    with pytest.raises(KnowledgeBaseError) as error:
        load_knowledge_base(tmp_path)

    assert str(error.value).startswith(f"{file}: regra 2: ")


def test_file_with_bom_is_accepted(tmp_path: Path) -> None:
    write(tmp_path, "\ufeff" + VALID)

    assert [chunk.id for chunk in load_knowledge_base(tmp_path).chunks] == ["troca#1", "troca#2"]


def test_less_than_sign_in_answer_is_not_html(tmp_path: Path) -> None:
    write(tmp_path, faq_answer("Compras <199 pagam frete."))

    assert load_knowledge_base(tmp_path).faq[0].answer == "Compras <199 pagam frete."


def test_repeated_id_is_rejected(tmp_path: Path) -> None:
    write(tmp_path, VALID)
    copy = write(tmp_path, VALID, "troca-2")

    with pytest.raises(KnowledgeBaseError) as error:
        load_knowledge_base(tmp_path)

    assert str(error.value).startswith(f"{copy}: regra 2: ")


def test_file_not_in_utf8_is_rejected(tmp_path: Path) -> None:
    file = tmp_path / "troca.md"
    file.write_bytes(VALID.encode("latin-1"))

    with pytest.raises(KnowledgeBaseError) as error:
        load_knowledge_base(tmp_path)

    assert str(error.value).startswith(f"{file}: regra 1: ")
    assert "UTF-8" in str(error.value)


@pytest.mark.parametrize("name", ["", "missing"])
def test_folder_missing_or_without_documents_is_rejected(tmp_path: Path, name: str) -> None:
    (tmp_path / "notas.txt").touch()
    folder = tmp_path / name

    with pytest.raises(KnowledgeBaseError) as error:
        load_knowledge_base(folder)

    assert str(error.value).startswith(f"{folder}: regra 7: ")


async def test_invalid_document_stops_startup(make_app: MakeApp, tmp_path: Path) -> None:
    file = write(tmp_path, VALID.replace("Conteúdo fictício", "Conteúdo"))
    app = make_app(settings=make_settings(rag_knowledge_base_path=tmp_path))

    with pytest.raises(KnowledgeBaseError) as error:
        async with app.router.lifespan_context(app):
            pass

    assert str(error.value).startswith(f"{file}: regra 3: ")
