"""The tool-calling loop, tested with a scripted fake LLM: no network, no database."""

import asyncio
import json

from app.services.assistant import MAX_ROUNDS, ask
from app.services.assistant_tools import bounded_int, place_matches


def tool_call(name: str, args: dict, call_id: str = "call_1") -> dict:
    return {
        "tool_calls": [
            {
                "id": call_id,
                "type": "function",
                "function": {"name": name, "arguments": json.dumps(args)},
            }
        ]
    }


class FakeLLM:
    """Returns scripted replies and records the messages it was sent."""

    def __init__(self, *replies: dict):
        self.replies = list(replies)
        self.calls: list[list[dict]] = []

    async def __call__(self, messages: list[dict], tools: list[dict]) -> dict:
        self.calls.append(list(messages))
        return self.replies.pop(0)


def run(coro):
    return asyncio.run(coro)


def test_answers_directly_without_tools():
    llm = FakeLLM({"content": "All good."})
    result = run(ask("Status?", llm, {}, []))
    assert result == {"answer": "All good.", "toolCalls": []}


def test_calls_a_tool_and_feeds_the_result_back():
    seen = {}

    async def list_shipments(args):
        seen.update(args)
        return {"count": 1, "shipments": [{"shipment_id": 7, "destination": "Dubai"}]}

    llm = FakeLLM(
        tool_call("list_shipments", {"destination": "dubai"}),
        {"content": "Shipment 7 is going to Dubai."},
    )
    result = run(ask("Which go to Dubai?", llm, {"list_shipments": list_shipments}, []))

    assert seen == {"destination": "dubai"}
    assert result["answer"] == "Shipment 7 is going to Dubai."
    assert result["toolCalls"] == [
        {"name": "list_shipments", "arguments": {"destination": "dubai"}}
    ]

    tool_message = llm.calls[1][-1]
    assert tool_message["role"] == "tool"
    assert tool_message["tool_call_id"] == "call_1"
    assert '"shipment_id": 7' in tool_message["content"]


def test_unknown_tools_and_failures_are_reported_to_the_model():
    async def broken(args):
        raise RuntimeError("database down")

    llm = FakeLLM(
        tool_call("does_not_exist", {}, "a"),
        tool_call("broken", {}, "b"),
        {"content": "Sorry, I could not get the data."},
    )
    result = run(ask("?", llm, {"broken": broken}, []))

    assert "Unknown tool" in llm.calls[1][-1]["content"]
    assert "failed" in llm.calls[2][-1]["content"]
    assert "database down" not in llm.calls[2][-1]["content"]  # internals stay private
    assert result["answer"] == "Sorry, I could not get the data."


def test_invalid_json_arguments_become_empty():
    seen = {}

    async def tool(args):
        seen["args"] = args
        return {}

    bad = {
        "tool_calls": [
            {"id": "x", "type": "function", "function": {"name": "t", "arguments": "{oops"}}
        ]
    }
    run(ask("?", FakeLLM(bad, {"content": "ok"}), {"t": tool}, []))
    assert seen["args"] == {}


def test_stops_after_max_rounds():
    async def tool(args):
        return {}

    llm = FakeLLM(*[tool_call("t", {}, str(i)) for i in range(MAX_ROUNDS)])
    result = run(ask("?", llm, {"t": tool}, []))
    assert "could not finish" in result["answer"]
    assert len(result["toolCalls"]) == MAX_ROUNDS


def test_bounded_int_clamps_untrusted_numbers():
    assert bounded_int("12", 24, 1, 168) == 12
    assert bounded_int(10_000, 24, 1, 168) == 168
    assert bounded_int(-5, 24, 1, 168) == 1
    assert bounded_int("abc", 24, 1, 168) == 24
    assert bounded_int(None, 24, 1, 168) == 24


def test_place_matches_name_or_city():
    assert place_matches("Rashid Hospital", "dubai")
    assert place_matches("Rashid Hospital", "Rashid")
    assert place_matches("Al Qassimi Hospital, Sharjah", "SHARJAH")
    assert place_matches("Cleveland Clinic Abu Dhabi", "")
    assert not place_matches("Al Ain Hospital", "dubai")
