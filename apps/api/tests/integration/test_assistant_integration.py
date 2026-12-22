"""Assistant tools against real data, and the /assistant/ask endpoint with a fake LLM."""

import asyncio
import json

from app.core.config import settings
from app.db import SessionLocal
from app.services import llm
from app.services.assistant_tools import CITY, make_tools


async def _call(name: str, args: dict) -> dict:
    async with SessionLocal() as s:
        return await make_tools(s)[name](args)


def call(name: str, args: dict) -> dict:
    return asyncio.run(_call(name, args))


def test_list_shipments_filters_by_city(client, shipment):
    city = CITY[shipment["destination"]]
    result = call("list_shipments", {"destination": city})
    assert result["count"] >= 1
    assert all(s["destination_city"] == city for s in result["shipments"])


def test_list_shipments_with_open_alerts(client, shipment, ingest):
    assert call("list_shipments", {"with_open_alerts": True})["count"] == 0
    ingest(temp=9.5)
    result = call("list_shipments", {"with_open_alerts": True})
    assert [s["shipment_id"] for s in result["shipments"]] == [shipment["id"]]


def test_temperature_summary(client, shipment, ingest):
    ingest(temp=5.0, seconds_ago=20)
    ingest(temp=9.0)

    summary = call("get_temperature_summary", {"shipment_id": shipment["id"], "hours": 1})
    assert summary["readings"] == 2
    assert summary["min_c"] == 5.0
    assert summary["max_c"] == 9.0
    assert summary["pct_out_of_range"] == 50.0

    assert "error" in call("get_temperature_summary", {"shipment_id": 999})


def test_ask_endpoint_with_a_fake_llm(client, monkeypatch):
    replies = [
        {
            "tool_calls": [
                {
                    "id": "c1",
                    "type": "function",
                    "function": {"name": "list_shipments", "arguments": json.dumps({})},
                }
            ]
        },
        {"content": "There are 5 shipments."},
    ]
    seen_tool_results = []

    async def fake_chat(messages, tools):
        if messages[-1]["role"] == "tool":
            seen_tool_results.append(json.loads(messages[-1]["content"]))
        return replies.pop(0)

    monkeypatch.setattr(settings, "llm_api_key", "test")
    monkeypatch.setattr(llm, "chat", fake_chat)

    r = client.post("/assistant/ask", json={"question": "How many shipments?"})
    assert r.status_code == 200
    assert r.json() == {
        "answer": "There are 5 shipments.",
        "toolCalls": [{"name": "list_shipments", "arguments": {}}],
    }
    assert seen_tool_results[0]["count"] == 5  # the model really got the live data


def test_ask_endpoint_validation_and_missing_key(client, monkeypatch):
    monkeypatch.setattr(settings, "llm_api_key", "")
    assert client.post("/assistant/ask", json={"question": "Hi"}).status_code == 503
    assert client.post("/assistant/ask", json={"question": ""}).status_code == 422


def test_ask_is_rate_limited(client, monkeypatch):
    from app.core.config import settings
    from app.services.rate_limit import limits

    monkeypatch.setattr(settings, "llm_api_key", "")  # never call the real LLM
    monkeypatch.setattr(limits.user, "limit", 2)

    for _ in range(2):
        assert client.post("/assistant/ask", json={"question": "hi"}).status_code != 429

    r = client.post("/assistant/ask", json={"question": "hi"})
    assert r.status_code == 429
    assert int(r.headers["retry-after"]) > 0
