"""Rota GET /api/faq."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from support_api.context import AppContext, get_context

router = APIRouter()


class FaqSource(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True)

    document_id: str
    title: str


class FaqEntry(BaseModel):
    id: str
    category: str
    question: str
    answer: str
    source: FaqSource


class FaqResponse(BaseModel):
    items: list[FaqEntry]


@router.get("/api/faq")
async def faq(context: Annotated[AppContext, Depends(get_context)]) -> FaqResponse:
    return FaqResponse(
        items=[
            FaqEntry(
                id=item.id,
                category=item.category,
                question=item.question,
                answer=item.answer,
                source=FaqSource(document_id=item.document_id, title=item.title),
            )
            for item in context.knowledge.faq
        ]
    )
