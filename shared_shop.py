"""Shared client, retry/backoff, concurrency cap, and Frosty Scoop shop data."""

import asyncio
import os
import random
import time
from typing import Any, Callable, List, Optional, Type, TypeVar

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

load_dotenv()

T = TypeVar("T", bound=BaseModel)

DEFAULT_FAST_MODEL = os.environ.get("GEMINI_FAST_MODEL", "gemini-3.5-flash-lite")
DEFAULT_SMART_MODEL = os.environ.get("GEMINI_SMART_MODEL", "gemini-3.5-flash-lite")

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
MAX_CALL_CONCURRENCY = int(os.environ.get("GEMINI_MAX_CONCURRENCY", "2"))
_SEMAPHORE: Optional[asyncio.Semaphore] = None

_api_key = os.environ.get("GEMINI_API_KEY")
if not _api_key:
    raise RuntimeError(
        "GEMINI_API_KEY is missing. Copy .env.example to .env and set your key."
    )

client = genai.Client(api_key=_api_key)

# ---------------------------------------------------------------------------
# Mock Frosty Scoop Knowledge Base, Menu & Orders
# ---------------------------------------------------------------------------
SHOP_POLICIES = [
    "Hours: Frosty Scoop is open daily from 11:00 AM to 11:00 PM.",
    "Melted Delivery Policy: Customers reporting a melted delivery within 2 hours receive a free replacement tub or full refund.",
    "Allergens: Classic flavors contain dairy. Fruit sorbets (Mango, Berry) are dairy-free and vegan. Pistachio & Hazelnut contain tree nuts.",
    "Catering: Bulk party tubs (4L) require 48 hours advance notice and include cones and scoops.",
]

FLAVOR_MENU = {
    "belgian chocolate": {"price": 140, "type": "dairy", "allergens": ["milk", "soy"], "in_stock": True},
    "mango sorbet": {"price": 120, "type": "vegan", "allergens": [], "in_stock": True},
    "roasted pistachio": {"price": 160, "type": "dairy", "allergens": ["milk", "tree nuts"], "in_stock": True},
    "salted caramel": {"price": 150, "type": "dairy", "allergens": ["milk"], "in_stock": False},
}

MOCK_ORDERS = {
    "FS-101": {"item": "2x Belgian Chocolate Tubs", "status": "Delivered 45 minutes ago", "total": 280},
    "FS-202": {"item": "1x Mango Sorbet Party Tub", "status": "Out for delivery", "total": 450},
    "FS-303": {"item": "3x Roasted Pistachio Cones", "status": "Preparing at counter", "total": 480},
}


def retrieve_policy(query: str, top_k: int = 2) -> List[str]:
    """Simple keyword retriever over Frosty Scoop shop policies."""
    terms = set(query.lower().split())
    scored = []
    for doc in SHOP_POLICIES:
        overlap = len(terms.intersection(doc.lower().split()))
        scored.append((overlap, doc))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [doc for score, doc in scored[:top_k] if score > 0]


def lookup_order(order_id: str) -> str:
    """Look up a Frosty Scoop customer order by ID (e.g., 'FS-101')."""
    info = MOCK_ORDERS.get(order_id.upper())
    if not info:
        return f"Order {order_id} not found."
    return f"{order_id.upper()}: {info['item']} | Status: {info['status']} | Total: INR {info['total']}"


def check_flavor_info(flavor_name: str) -> str:
    """Check price, stock status, and allergen details for a flavor."""
    info = FLAVOR_MENU.get(flavor_name.lower().strip())
    if not info:
        return f"Flavor '{flavor_name}' is not on today's menu."
    allergens = ", ".join(info["allergens"]) if info["allergens"] else "none"
    stock = "In stock" if info["in_stock"] else "Sold out"
    return f"{flavor_name.title()}: INR {info['price']} | {info['type']} | Allergens: {allergens} | {stock}"


# ---------------------------------------------------------------------------
# Retry/Backoff & LLM Helpers
# ---------------------------------------------------------------------------
def _get_semaphore() -> asyncio.Semaphore:
    global _SEMAPHORE
    if _SEMAPHORE is None:
        _SEMAPHORE = asyncio.Semaphore(MAX_CALL_CONCURRENCY)
    return _SEMAPHORE


def _is_retryable(exc: Exception) -> bool:
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    if code in RETRYABLE_STATUS_CODES:
        return True
    msg = str(exc)
    return any(f"{c} " in msg or f"'{c}'" in msg for c in RETRYABLE_STATUS_CODES)


def _call_with_retry(fn: Callable[[], Any], max_attempts: int = 5) -> Any:
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except Exception as exc:
            if attempt == max_attempts or not _is_retryable(exc):
                raise
            sleep_s = min(60.0, (2 ** attempt) + random.uniform(0.2, 1.0))
            time.sleep(sleep_s)


def generate_text(
    prompt: str,
    system: Optional[str] = None,
    model: str = DEFAULT_FAST_MODEL,
    tools: Optional[list[Callable]] = None,
    temperature: float = 0.2,
) -> str:
    """Generate plain text with optional system prompt and tools."""
    config = types.GenerateContentConfig(
        system_instruction=system,
        tools=tools,
        temperature=temperature,
    )
    response = _call_with_retry(
        lambda: client.models.generate_content(
            model=model,
            contents=prompt,
            config=config,
        )
    )
    return response.text or ""


async def agenerate_text(
    prompt: str,
    system: Optional[str] = None,
    model: str = DEFAULT_FAST_MODEL,
    tools: Optional[list[Callable]] = None,
    temperature: float = 0.2,
) -> str:
    async with _get_semaphore():
        return await asyncio.to_thread(
            generate_text, prompt, system, model, tools, temperature
        )


def generate_structured(
    prompt: str,
    schema: Type[T],
    system: Optional[str] = None,
    model: str = DEFAULT_FAST_MODEL,
    temperature: float = 0.1,
) -> T:
    """Generate JSON strictly conforming to a Pydantic model."""
    config = types.GenerateContentConfig(
        system_instruction=system,
        response_mime_type="application/json",
        response_schema=schema,
        temperature=temperature,
    )
    response = _call_with_retry(
        lambda: client.models.generate_content(
            model=model,
            contents=prompt,
            config=config,
        )
    )
    return schema.model_validate_json(response.text or "{}")


async def agenerate_structured(
    prompt: str,
    schema: Type[T],
    system: Optional[str] = None,
    model: str = DEFAULT_FAST_MODEL,
    temperature: float = 0.1,
) -> T:
    async with _get_semaphore():
        return await asyncio.to_thread(
            generate_structured, prompt, schema, system, model, temperature
        )
