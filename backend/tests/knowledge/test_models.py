from support_api.knowledge.models import KnowledgeChunk, from_document, to_document


def test_chunk_document_round_trip() -> None:
    chunk = KnowledgeChunk("troca#1", "troca", "Troca", "Prazo", "Troca - Prazo\nAté 30 dias.")

    document = to_document(chunk)

    assert (document.id, document.page_content) == ("troca#1", "Troca - Prazo\nAté 30 dias.")
    assert document.metadata == {"document_id": "troca", "title": "Troca", "section": "Prazo"}
    assert from_document(document) == chunk
