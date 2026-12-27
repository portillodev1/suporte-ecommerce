"""Leitor da base de conhecimento: valida o formato e divide cada documento em trechos."""

import re
from pathlib import Path

from support_api.knowledge.models import FaqItem, KnowledgeBase, KnowledgeChunk

# Ordem da FAQ. Documento fora da lista vai para o fim, em ordem alfabética.
DOCUMENT_ORDER = (
    "devolucao",
    "troca",
    "reembolso",
    "frete-prazos",
    "rastreamento",
    "cancelamento",
    "pagamento",
    "garantia-defeito",
    "cupons",
    "conta-senha",
    "privacidade",
    "canais-horarios",
)

FICTIONAL_NOTICE = "Conteúdo fictício"
FAQ_SECTION = "Perguntas frequentes"
MAX_SECTION_LENGTH = 1500
MAX_QUESTIONS = 4
MAX_ANSWER_LENGTH = 500

_HEADER_KEYS = {"id", "titulo", "categoria"}
_HEADER_LINE = re.compile(r"(\w+): +(\S.*)")
_ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_SECTION = re.compile(r"^##(?!#)(.*)$", re.MULTILINE)
_QUESTION = re.compile(r"^###(?!#)(.*)$", re.MULTILINE)
_MARKDOWN = re.compile(
    r"[*`|\[\]]|~~|(?<!\w)_\S|</?[a-zA-Z]|<!--"  # ênfase, código, tabela, link e HTML
    r"|^\s*(?:#|>|[-+]\s|\d+[.)]\s|[-=]{2,}\s*$)",  # título, citação, lista e linha horizontal
    re.MULTILINE,
)


class KnowledgeBaseError(Exception):
    """Base fora do formato. A mensagem cita o arquivo e a regra violada."""

    def __init__(self, path: Path, rule: int, message: str) -> None:
        super().__init__(f"{path}: regra {rule}: {message}")


def load_knowledge_base(path: Path) -> KnowledgeBase:
    files = sorted(path.glob("*.md"), key=_document_position) if path.is_dir() else []
    if not files:
        raise KnowledgeBaseError(path, 7, "a pasta da base não existe ou não tem arquivos .md")

    chunks: list[KnowledgeChunk] = []
    faq: list[FaqItem] = []
    for file in files:
        document = _load_document(file)
        chunks += document.chunks
        faq += document.faq
    return KnowledgeBase(tuple(chunks), tuple(faq))


def _document_position(file: Path) -> tuple[int, str]:
    known = file.stem in DOCUMENT_ORDER
    return (DOCUMENT_ORDER.index(file.stem) if known else len(DOCUMENT_ORDER), file.stem)


def _load_document(file: Path) -> KnowledgeBase:
    try:
        content = file.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise KnowledgeBaseError(file, 1, "o arquivo precisa estar em UTF-8") from error

    header, body = _parse_header(file, content)
    document_id, title = header["id"], header["titulo"]
    # O id igual ao nome do arquivo já garante que ele é único na pasta.
    if not _ID.fullmatch(document_id) or document_id != file.stem:
        raise KnowledgeBaseError(
            file, 2, "o id usa só a-z, 0-9 e hífen simples, e é igual ao nome do arquivo"
        )

    notice, sections = _split(_SECTION, body)
    if FICTIONAL_NOTICE not in notice:
        raise KnowledgeBaseError(
            file, 3, f'falta o aviso "{FICTIONAL_NOTICE}" antes da primeira seção'
        )
    _check_sections(file, sections)

    chunks = tuple(
        KnowledgeChunk(
            id=f"{document_id}#{number}",
            document_id=document_id,
            title=title,
            section=section,
            text=f"{title} - {section}\n{text}",
        )
        for number, (section, text) in enumerate(sections, start=1)
    )
    faq = tuple(
        FaqItem(
            id=f"{document_id}-{number}",
            category=header["categoria"],
            question=question,
            answer=answer,
            document_id=document_id,
            title=title,
        )
        for number, (question, answer) in enumerate(_parse_faq(file, sections[-1][1]), start=1)
    )
    return KnowledgeBase(chunks, faq)


def _parse_header(file: Path, content: str) -> tuple[dict[str, str], str]:
    lines = content.split("\n")
    matches = [_HEADER_LINE.fullmatch(line.rstrip()) for line in lines[1:4]]
    header = {match[1]: match[2] for match in matches if match}
    if (
        lines[0] != "---"
        or lines[4:5] != ["---"]
        or header.keys() != _HEADER_KEYS
        or any(value[0] in "\"'" for value in header.values())
    ):
        raise KnowledgeBaseError(
            file,
            1,
            "o cabeçalho fica entre duas linhas ---, com id, titulo e categoria preenchidos, "
            "um por linha, no formato chave: valor, sem aspas",
        )
    return header, "\n".join(lines[5:])


def _split(heading: re.Pattern[str], text: str) -> tuple[str, list[tuple[str, str]]]:
    """Separa o texto antes do primeiro título e os pares de título e corpo."""
    before, *parts = heading.split(text)
    pairs = zip(parts[::2], parts[1::2], strict=True)
    return before.strip(), [(title.strip(), body.strip()) for title, body in pairs]


def _check_sections(file: Path, sections: list[tuple[str, str]]) -> None:
    if not sections:
        raise KnowledgeBaseError(file, 4, "falta pelo menos uma seção ##")
    for title, text in sections:
        if not title or not text or len(text) > MAX_SECTION_LENGTH:
            raise KnowledgeBaseError(
                file,
                4,
                f'a seção "{title}" precisa de título e de corpo com até '
                f"{MAX_SECTION_LENGTH} caracteres",
            )
    titles = [title for title, _ in sections]
    if titles.count(FAQ_SECTION) != 1 or titles[-1] != FAQ_SECTION:
        raise KnowledgeBaseError(
            file, 5, f'a seção "{FAQ_SECTION}" é obrigatória, única e a última'
        )


def _parse_faq(file: Path, text: str) -> list[tuple[str, str]]:
    before, questions = _split(_QUESTION, text)
    if before or not 1 <= len(questions) <= MAX_QUESTIONS:
        raise KnowledgeBaseError(
            file, 5, f"a FAQ tem só perguntas ### com resposta, de 1 a {MAX_QUESTIONS}"
        )
    return [(question, _parse_answer(file, question, answer)) for question, answer in questions]


def _parse_answer(file: Path, question: str, text: str) -> str:
    if len(question) < 2 or not question.endswith("?") or not text:
        raise KnowledgeBaseError(
            file, 5, f'a pergunta "{question}" precisa terminar em ? e ter resposta'
        )
    paragraphs = re.split(r"\n\s*\n", text)
    answer = "\n\n".join(" ".join(paragraph.split()) for paragraph in paragraphs)
    if _MARKDOWN.search(text) or len(answer) > MAX_ANSWER_LENGTH:
        raise KnowledgeBaseError(
            file,
            6,
            f'a resposta de "{question}" precisa ser texto simples, sem Markdown, com até '
            f"{MAX_ANSWER_LENGTH} caracteres",
        )
    return answer
