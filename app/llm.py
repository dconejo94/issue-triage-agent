"""Second opinion from an LLM when the baseline is unsure."""

from __future__ import annotations

import asyncio
from typing import Literal, Protocol

from pydantic import BaseModel

from app.config import Settings


class LLMLabels(BaseModel):
    type: Literal["bug", "feature", "docs", "question"]
    priority: Literal["high", "medium", "low"]


PROMPT = """You triage GitHub issues for a large open source project.
Label the issue with its type (bug, feature, docs, question) and priority
(high: breaks users or security now; medium: should land soon; low: backlog).
A cheaper model guessed type={type} and priority={priority}; correct it if it is wrong.

Title: {title}

Body:
{body}"""


class LLMClient(Protocol):
    async def label(
        self, title: str, body: str, guess_type: str, guess_priority: str
    ) -> LLMLabels: ...


class FakeLLM:
    """Deterministic stand-in: agrees with the baseline after an injectable delay."""

    def __init__(self, latency_ms: int = 0):
        self.latency_ms = latency_ms

    async def label(self, title, body, guess_type, guess_priority) -> LLMLabels:
        if self.latency_ms:
            await asyncio.sleep(self.latency_ms / 1000)
        return LLMLabels(type=guess_type, priority=guess_priority)


class LangChainLLM:
    def __init__(self, chat_model):
        self.chain = chat_model.with_structured_output(LLMLabels)

    async def label(self, title, body, guess_type, guess_priority) -> LLMLabels:
        return await self.chain.ainvoke(
            PROMPT.format(title=title, body=body[:4000], type=guess_type, priority=guess_priority)
        )


def build_llm(settings: Settings) -> LLMClient | None:
    provider = settings.llm_provider
    if provider == "none":
        return None
    if provider == "fake":
        return FakeLLM(settings.fake_llm_latency_ms)
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return LangChainLLM(ChatOpenAI(model=settings.llm_model, temperature=0))
    if provider == "azure":
        from langchain_openai import AzureChatOpenAI

        return LangChainLLM(AzureChatOpenAI(azure_deployment=settings.llm_model, temperature=0))
    raise ValueError(f"unknown LLM_PROVIDER: {provider}")
