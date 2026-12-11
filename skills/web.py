import asyncio
import functools
import re
import webbrowser
from urllib.parse import quote_plus

from google import genai
from google.genai import types

from config.settings import settings
from skills.registry import skill

_SITES = {
    "youtube": "https://www.youtube.com",
    "gmail": "https://mail.google.com",
    "google": "https://www.google.com",
    "github": "https://github.com",
    "whatsapp": "https://web.whatsapp.com",
    "maps": "https://maps.google.com",
    "wikipedia": "https://www.wikipedia.org",
    "linkedin": "https://www.linkedin.com",
}
_DOMAIN = re.compile(r"^[a-z0-9\-]+(\.[a-z0-9\-]+)+(/\S*)?$", re.IGNORECASE)


@functools.cache
def _client() -> genai.Client:
    return genai.Client(api_key=settings.gemini_api_key)


@skill(
    "open_website",
    "Open a website in the default browser, by common name (youtube, gmail) or by address.",
    {
        "type": "object",
        "properties": {"site": {"type": "string", "description": "Site name or address, e.g. youtube or example.com"}},
        "required": ["site"],
    },
)
async def open_website(site: str) -> str:
    cleaned = site.strip()
    if cleaned.lower() in _SITES:
        url = _SITES[cleaned.lower()]
    elif cleaned.lower().startswith(("http://", "https://")):
        url = cleaned
    elif _DOMAIN.match(cleaned):
        url = f"https://{cleaned}"
    else:
        return f"I don't know a website called {site}. Give me the full address or ask me to search for it."
    await asyncio.to_thread(webbrowser.open, url)
    return f"Opened {site}."


@skill(
    "web_search",
    "Open a Google search for the query in the default browser, so the user can see the results.",
    {
        "type": "object",
        "properties": {"query": {"type": "string"}},
        "required": ["query"],
    },
)
async def web_search(query: str) -> str:
    await asyncio.to_thread(webbrowser.open, f"https://www.google.com/search?q={quote_plus(query)}")
    return f"Searching for {query}."


@skill(
    "web_lookup",
    "Look up current information (news, weather, sports, prices, recent facts) and return a short answer.",
    {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "A complete question, including the city for weather"}},
        "required": ["query"],
    },
)
async def web_lookup(query: str) -> str:
    config = types.GenerateContentConfig(
        system_instruction="Answer from current web results in at most three short plain spoken sentences. No markdown.",
        tools=[types.Tool(google_search=types.GoogleSearch())],
        max_output_tokens=settings.max_tokens,
        thinking_config=types.ThinkingConfig(thinking_level="low"),
    )
    response = await _client().aio.models.generate_content(
        model=settings.llm_model, contents=query, config=config
    )
    return (response.text or "").strip() or "I could not find an answer."