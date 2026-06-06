"""
Thin async wrapper around the OpenAI Chat Completions API.
Replaces langchain-openai.ChatOpenAI — no tiktoken dependency.

Usage (same pattern as LangChain chains):
    from backend.llm import chat

    messages = prompt_template.format_messages(**variables)
    response = await chat(messages, temperature=0.0)
    # response.content  -> str
    # response.usage    -> {"input": int, "output": int}
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from openai import AsyncOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage
from langchain_core.prompt_values import ChatPromptValue

from backend.config import settings

_client: Optional[AsyncOpenAI] = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _client


def _to_openai_msgs(messages: List[BaseMessage]) -> List[Dict[str, str]]:
    role_map = {
        HumanMessage: "user",
        SystemMessage: "system",
        AIMessage: "assistant",
    }
    result = []
    for m in messages:
        role = role_map.get(type(m), "user")
        result.append({"role": role, "content": m.content})
    return result


@dataclass
class LLMResponse:
    content: str
    usage_metadata: Dict[str, int] = field(default_factory=dict)


async def chat(
    messages,
    model: Optional[str] = None,
    temperature: float = 0.1,
) -> LLMResponse:
    """
    Call the OpenAI Chat API.
    `messages` can be a ChatPromptValue (from prompt.format_messages())
    or a plain list of LangChain BaseMessage objects.
    """
    if isinstance(messages, ChatPromptValue):
        msgs = messages.to_messages()
    else:
        msgs = messages

    openai_msgs = _to_openai_msgs(msgs)
    client = _get_client()

    resp = await client.chat.completions.create(
        model=model or settings.openai_model,
        messages=openai_msgs,
        temperature=temperature,
    )

    choice = resp.choices[0]
    usage = resp.usage
    return LLMResponse(
        content=choice.message.content or "",
        usage_metadata={
            "input_tokens": usage.prompt_tokens if usage else 0,
            "output_tokens": usage.completion_tokens if usage else 0,
        },
    )


class SimpleLLM:
    """Drop-in for ChatOpenAI — supports `prompt | llm` chain syntax via __ror__."""

    def __init__(self, model: Optional[str] = None, temperature: float = 0.1):
        self.model = model or settings.openai_model
        self.temperature = temperature

    async def ainvoke(self, prompt_value) -> LLMResponse:
        return await chat(prompt_value, model=self.model, temperature=self.temperature)
