"""Tool-calling loop. The model never touches the database: it only sees tool results."""

import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

log = logging.getLogger("assistant")

Tool = Callable[[dict[str, Any]], Awaitable[Any]]
Chat = Callable[[list[dict], list[dict]], Awaitable[dict]]

MAX_ROUNDS = 5

SYSTEM = (
    "You are the operations assistant of ColdChain Pulse, a real-time monitor for "
    "refrigerated pharmaceutical shipments across the UAE. Answer only from the data "
    "returned by the tools; never invent shipments, numbers or times. If a filter returns "
    "no shipments, say that no shipments match that filter at all, rather than implying "
    "they exist without alerts, and mention which destinations do exist if you know them. "
    "Be brief: a short sentence or a compact list. Mention shipment ids and device serials "
    "so the operator can find them on the map. Temperatures are in °C."
)


async def ask(
    question: str,
    chat: Chat,
    tools: dict[str, Tool],
    specs: list[dict],
    history: list[dict] | None = None,
) -> dict:
    """Answer a question, letting the model call tools for up to MAX_ROUNDS rounds."""
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM},
        *(history or []),
        {"role": "user", "content": question},
    ]
    used: list[dict] = []

    for _ in range(MAX_ROUNDS):
        reply = await chat(messages, specs)
        calls = reply.get("tool_calls") or []
        if not calls:
            return {"answer": reply.get("content") or "", "toolCalls": used}

        messages.append({"role": "assistant", "content": reply.get("content"), "tool_calls": calls})
        for call in calls:
            name = call["function"]["name"]
            try:
                args = json.loads(call["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}

            if name not in tools:
                result: Any = {"error": f"Unknown tool {name}"}
            else:
                try:
                    result = await tools[name](args)
                except Exception:  # a failing tool must not break the conversation
                    log.exception("Tool %s failed", name)
                    result = {"error": f"Tool {name} failed"}

            used.append({"name": name, "arguments": args})
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "name": name,
                    "content": json.dumps(result, default=str),
                }
            )

    return {
        "answer": "I could not finish the answer within the allowed number of steps.",
        "toolCalls": used,
    }
