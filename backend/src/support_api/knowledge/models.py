"""Tipos da base de conhecimento, compartilhados por FAQ, indexação e busca."""

from dataclasses import dataclass

from langchain_core.documents import Document


@dataclass(frozen=True, slots=True)
class KnowledgeChunk:
    id: str
    document_id: str
    title: str
    section: str
    text: str


@dataclass(frozen=True, slots=True)
class FaqItem:
    id: str
    category: str
    question: str
    answer: str
    document_id: str
    title: str


@dataclass(frozen=True, slots=True)
class KnowledgeBase:
    chunks: tuple[KnowledgeChunk, ...] = ()
    faq: tuple[FaqItem, ...] = ()


def to_document(chunk: KnowledgeChunk) -> Document:
    return Document(
        id=chunk.id,
        page_content=chunk.text,
        metadata={
            "document_id": chunk.document_id,
            "title": chunk.title,
            "section": chunk.section,
        },
    )


def from_document(document: Document) -> KnowledgeChunk:
    return KnowledgeChunk(
        id=document.id or "",
        document_id=document.metadata["document_id"],
        title=document.metadata["title"],
        section=document.metadata["section"],
        text=document.page_content,
    )
