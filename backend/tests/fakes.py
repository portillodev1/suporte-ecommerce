"""Fakes dos provedores de IA. O teste de paridade em `ai/` garante que imitam a biblioteca real."""

import asyncio
from collections import deque
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Literal

import pytest
from langchain_core.callbacks import AsyncCallbackManagerForLLMRun, CallbackManagerForLLMRun
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel, LanguageModelInput
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from langchain_core.runnables import RunnableConfig
from pydantic import PrivateAttr

from support_api.ai.providers import ModelCatalog, Providers


@dataclass
class ChatScript:
    """Roteiro de uma chamada: textos, demoras e como termina."""

    texts: tuple[str, ...] = ()
    first_delay: float = 0
    chunk_delay: float = 0
    error: Exception | None = None  # Lançada depois de `error_after` textos.
    error_after: int = 0
    done: bool = True
    done_reason: str = "stop"


@dataclass
class ChatCall:
    messages: list[BaseMessage]
    stop: list[str] | None
    kwargs: dict[str, Any]
    outcome: Literal["running", "finished", "failed", "cancelled", "closed"] = "running"


class FakeChatModel(BaseChatModel):
    """Segue um roteiro por chamada. Chamada sem roteiro falha o teste."""

    _scripts: deque[ChatScript] = PrivateAttr(default_factory=deque)
    _calls: list[ChatCall] = PrivateAttr(default_factory=list)

    def __init__(self, *scripts: ChatScript) -> None:
        super().__init__()
        self._scripts.extend(scripts)

    @property
    def calls(self) -> list[ChatCall]:
        return self._calls

    @property
    def _llm_type(self) -> str:
        return "fake"

    def _require_script(self) -> None:
        if not self._scripts:
            # pytest.fail lança BaseException: um `except Exception` do código não a esconde.
            pytest.fail("FakeChatModel chamado sem roteiro")

    async def ainvoke(
        self,
        input: LanguageModelInput,
        config: RunnableConfig | None = None,
        *,
        stop: list[str] | None = None,
        **kwargs: Any,
    ) -> AIMessage:
        # Conferido aqui porque o ainvoke do LangChain troca BaseException por AttributeError.
        self._require_script()
        return await super().ainvoke(input, config, stop=stop, **kwargs)

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        raise NotImplementedError("Use a versão assíncrona.")

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: AsyncCallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        final: ChatGenerationChunk | None = None
        async for chunk in self._astream(messages, stop, **kwargs):
            final = chunk if final is None else final + chunk
        if final is None:
            raise ValueError("No data received from Ollama stream.")
        return ChatResult(
            generations=[
                ChatGeneration(
                    message=AIMessage(content=final.text), generation_info=final.generation_info
                )
            ]
        )

    async def _astream(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: AsyncCallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[ChatGenerationChunk]:
        call = ChatCall(messages, stop, kwargs)
        self._calls.append(call)
        self._require_script()
        script = self._scripts.popleft()
        try:
            await asyncio.sleep(script.first_delay)
            for index, text in enumerate(script.texts):
                if script.error and index == script.error_after:
                    raise script.error
                if index:
                    await asyncio.sleep(script.chunk_delay)
                yield ChatGenerationChunk(message=AIMessageChunk(content=text))
            if script.error:
                raise script.error
            if script.done:
                yield ChatGenerationChunk(
                    message=AIMessageChunk(content=""),
                    generation_info={"done": True, "done_reason": script.done_reason},
                )
            call.outcome = "finished"
        except asyncio.CancelledError:
            call.outcome = "cancelled"
            raise
        except GeneratorExit:
            call.outcome = "closed"
            raise
        except Exception:
            call.outcome = "failed"
            raise


@dataclass
class FakeEmbeddings(Embeddings):
    vectors: dict[str, list[float]] = field(default_factory=dict)
    default: list[float] = field(default_factory=lambda: [1.0, 0.0])
    delay: float = 0
    error: Exception | None = None
    texts: list[str] = field(default_factory=list)

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        self.texts.extend(texts)
        await asyncio.sleep(self.delay)
        if self.error:
            raise self.error
        return [self.vectors.get(text, self.default) for text in texts]

    async def aembed_query(self, text: str) -> list[float]:
        return (await self.aembed_documents([text]))[0]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError("Use a versão assíncrona.")

    def embed_query(self, text: str) -> list[float]:
        raise NotImplementedError("Use a versão assíncrona.")


@dataclass
class FakeModelCatalog:
    models: list[str] = field(default_factory=lambda: ["gemma4:12b", "bge-m3:latest"])
    error: Exception | None = None

    async def list_models(self) -> list[str]:
        if self.error:
            raise self.error
        return self.models


def make_providers(
    *,
    embeddings: Embeddings | None = None,
    chat_model: BaseChatModel | None = None,
    rewrite_model: BaseChatModel | None = None,
    model_catalog: ModelCatalog | None = None,
) -> Providers:
    return Providers(
        embeddings=embeddings or FakeEmbeddings(),
        chat_model=chat_model or FakeChatModel(),
        rewrite_model=rewrite_model or FakeChatModel(),
        model_catalog=model_catalog or FakeModelCatalog(),
    )
