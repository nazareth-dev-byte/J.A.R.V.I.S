from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from google import genai
from google.genai import types

from config.settings import settings


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class LLMResponse:
    text: str
    tool_calls: list[ToolCall]
    assistant_message: dict[str, Any]


class LLMBackend(ABC):
    @abstractmethod
    async def complete(
        self, system: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> LLMResponse: ...

    @abstractmethod
    def tool_results_message(self, results: list[tuple[ToolCall, str]]) -> dict[str, Any]: ...


class ClaudeBackend(LLMBackend):
    def __init__(self) -> None:
        self._client = genai.Client(api_key=settings.gemini_api_key)

    async def complete(
        self, system: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> LLMResponse:
        config = types.GenerateContentConfig(
            system_instruction=system,
            max_output_tokens=settings.max_tokens,
            thinking_config=types.ThinkingConfig(thinking_level="low"),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            tools=self._build_tools(tools),
        )
        response = await self._client.aio.models.generate_content(
            model=settings.llm_model,
            contents=self._to_contents(messages),
            config=config,
        )

        texts: list[str] = []
        calls: list[ToolCall] = []
        blocks: list[dict[str, Any]] = []
        candidates = response.candidates or []
        parts = candidates[0].content.parts if candidates and candidates[0].content else []
        for part in parts or []:
            if part.function_call:
                call = ToolCall(
                    id=part.function_call.id or "",
                    name=part.function_call.name,
                    arguments=dict(part.function_call.args or {}),
                )
                calls.append(call)
                blocks.append(
                    {
                        "type": "tool_use",
                        "id": call.id,
                        "name": call.name,
                        "input": call.arguments,
                        "signature": part.thought_signature,
                    }
                )
            elif part.text and not part.thought:
                texts.append(part.text)
                blocks.append({"type": "text", "text": part.text})

        text = " ".join(texts).strip()
        if not text and not calls:
            text = "I could not generate a response to that."
            blocks.append({"type": "text", "text": text})
        return LLMResponse(text, calls, {"role": "assistant", "content": blocks})

    def tool_results_message(self, results: list[tuple[ToolCall, str]]) -> dict[str, Any]:
        return {
            "role": "user",
            "content": [
                {"type": "tool_result", "tool_use_id": call.id, "name": call.name, "content": output}
                for call, output in results
            ],
        }

    @staticmethod
    def _build_tools(tools: list[dict[str, Any]]) -> list[types.Tool] | None:
        if not tools:
            return None
        declarations = []
        for tool in tools:
            schema = tool["parameters"]
            declarations.append(
                types.FunctionDeclaration(
                    name=tool["name"],
                    description=tool["description"],
                    parameters_json_schema=schema if schema.get("properties") else None,
                )
            )
        return [types.Tool(function_declarations=declarations)]

    @staticmethod
    def _to_part(block: dict[str, Any]) -> types.Part:
        kind = block["type"]
        if kind == "text":
            return types.Part.from_text(text=block["text"])
        if kind == "tool_use":
            return types.Part(
                function_call=types.FunctionCall(
                    id=block["id"] or None, name=block["name"], args=block["input"]
                ),
                thought_signature=block.get("signature"),
            )
        return types.Part(
            function_response=types.FunctionResponse(
                id=block["tool_use_id"] or None,
                name=block["name"],
                response={"result": block["content"]},
            )
        )

    @classmethod
    def _to_contents(cls, messages: list[dict[str, Any]]) -> list[types.Content]:
        contents: list[types.Content] = []
        for message in messages:
            role = "model" if message["role"] == "assistant" else "user"
            content = message["content"]
            if isinstance(content, str):
                parts = [types.Part.from_text(text=content)]
            else:
                parts = [cls._to_part(block) for block in content]
            if parts:
                contents.append(types.Content(role=role, parts=parts))
        return contents