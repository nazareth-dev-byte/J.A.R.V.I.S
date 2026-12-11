import asyncio

from memory.store import memory_store
from skills.registry import skill


@skill(
    "remember_fact",
    "Save a fact to long-term memory. Only use when the user explicitly asks to remember something.",
    {
        "type": "object",
        "properties": {
            "content": {"type": "string", "description": "The fact, written as one short complete sentence"}
        },
        "required": ["content"],
    },
)
async def remember_fact(content: str) -> str:
    await asyncio.to_thread(memory_store.add, content)
    return "Saved."


@skill(
    "recall_facts",
    "Search long-term memory for saved facts. Leave the query empty to list the most recent ones.",
    {"type": "object", "properties": {"query": {"type": "string"}}},
)
async def recall_facts(query: str = "") -> str:
    facts = await asyncio.to_thread(memory_store.search, query)
    if not facts:
        return "Nothing saved matches that."
    return "; ".join(fact.content for fact in facts)


@skill(
    "forget_fact",
    "Delete saved facts that match the given text. Only use when the user asks to forget something.",
    {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "Words that identify the fact to delete"}},
        "required": ["query"],
    },
)
async def forget_fact(query: str) -> str:
    removed = await asyncio.to_thread(memory_store.delete_matching, query)
    return f"Forgot {removed} item{'s' if removed != 1 else ''}." if removed else "Nothing matched."