"""Rota POST /api/dev/search, que o `app.py` só inclui em development."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from support_api.common.requests import ChatRequest, ready_chat_request
from support_api.context import AppContext, get_context
from support_api.retrieval.retriever import search

router = APIRouter()


class _CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class SearchResult(_CamelModel):
    document_id: str
    title: str
    section: str
    score: float


class SearchResponse(_CamelModel):
    query: str
    min_score: float
    results: list[SearchResult]


@router.post("/api/dev/search")
async def dev_search(
    request: Annotated[ChatRequest, Depends(ready_chat_request)],
    context: Annotated[AppContext, Depends(get_context)],
) -> SearchResponse:
    found = await search(context, request.message, min_score=None)
    return SearchResponse(
        query=request.message,
        min_score=context.settings.rag_min_score,
        results=[
            SearchResult(
                document_id=item.chunk.document_id,
                title=item.chunk.title,
                section=item.chunk.section,
                score=item.score,
            )
            for item in found
        ],
    )
