"""Rota POST /api/dev/search, que o `app.py` só inclui em development."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from support_api.common.requests import ChatRequest, cancel_on_disconnect, ready_chat_request
from support_api.context import AppContext, get_context
from support_api.retrieval.retriever import search
from support_api.retrieval.rewriter import rewrite_question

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
    http_request: Request,
    request: Annotated[ChatRequest, Depends(ready_chat_request)],
    context: Annotated[AppContext, Depends(get_context)],
) -> SearchResponse:
    query = await cancel_on_disconnect(
        http_request, rewrite_question(context, request.message, request.history)
    )
    found = await search(context, query, min_score=None)
    return SearchResponse(
        query=query,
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
