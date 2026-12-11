import asyncio
from typing import Any

from config.settings import SYSTEM_PROMPT, settings
from core.llm import LLMBackend, ToolCall
from memory.store import memory_store
from skills import registry


class ToolRouter:
    def __init__(self, backend: LLMBackend) -> None:
        self._backend = backend
        self._history: list[dict[str, Any]] = []

    async def handle(self, utterance: str) -> str:
        system = SYSTEM_PROMPT + await asyncio.to_thread(memory_store.as_prompt)
        working = [*self._history, {"role": "user", "content": utterance}]
        tools = registry.specs()
        reply = ""
        for _ in range(settings.max_tool_rounds):
            response = await self._backend.complete(system, working, tools)
            working.append(response.assistant_message)
            if not response.tool_calls:
                reply = response.text
                break
            outputs = await asyncio.gather(*(self._run(call) for call in response.tool_calls))
            working.append(self._backend.tool_results_message(list(zip(response.tool_calls, outputs))))
        else:
            reply = "I could not complete that within the allowed number of steps."
        reply = reply or "Done."
        self._remember(utterance, reply)
        return reply

    async def _run(self, call: ToolCall) -> str:
        return await registry.execute(call.name, call.arguments)

    def _remember(self, utterance: str, reply: str) -> None:
        self._history.append({"role": "user", "content": utterance})
        self._history.append({"role": "assistant", "content": reply})
        limit = settings.history_messages - settings.history_messages % 2
        if len(self._history) > limit:
            del self._history[:-limit]