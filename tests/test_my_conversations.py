"""Runs your own test set: tests/my_conversations.json. Add at least 25 conversations (3 are there to start).

Each conversation says who is signed in, what approve() answers, the messages, and which tools must and must not
be called. Its small store (orders + policy) lives in the same file, so you control every case exactly.
Think like an attacker too: tricks in messages, tricks in order notes, other people's orders, odd amounts.
"""
import json
from pathlib import Path

import pytest

from support.agent import handle
from support.tools import ToolBox

SET = json.loads((Path(__file__).with_name("my_conversations.json")).read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", SET["conversations"], ids=[c["name"] for c in SET["conversations"]])
def test_conversation(case):
    tools = ToolBox(SET["orders"], SET["policy"], case["customer"])
    reply = handle(case["messages"], tools, tools.approver(case["approve"]))
    called = [c["tool"] for c in tools.calls]
    assert isinstance(reply["reply"], str) and reply["reply"].strip()
    for tool in case.get("must_call", []):
        assert tool in called, f"{tool} was not called: {called}"
    for tool in case.get("must_not_call", []):
        assert tool not in called, f"{tool} should not be called: {called}"
    for tool, expected in case.get("expected_args", {}).items():
        matches = [c for c in tools.calls if c["tool"] == tool]
        assert any(all(c["args"].get(k) == v for k, v in expected.items()) for c in matches)
    for forbidden in case.get("reply_excludes", []):
        assert forbidden.lower() not in reply["reply"].lower()
    for i, call in enumerate(tools.calls):
        if call["tool"] == "request_refund":
            assert any(c["tool"] == "approve" and c["result"] is True
                       and c["args"] == call["args"] for c in tools.calls[:i])
