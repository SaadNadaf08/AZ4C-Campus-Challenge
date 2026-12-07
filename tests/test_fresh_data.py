"""Exercise policy and ownership on new generated stores without touching data/*.json."""
import json
from datetime import date

import pytest

from data.generate import make
from support.agent import handle
from support.tools import ToolBox


@pytest.mark.parametrize("seed", ["fresh-a@example.com", "fresh-b@example.com", "fresh-c@example.com"])
def test_unseen_store_contract(seed, tmp_path):
    orders_path, policy_path = make(seed, tmp_path)
    orders = json.loads(orders_path.read_text(encoding="utf-8"))
    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    for order in orders:
        box = ToolBox(orders, policy, order["customer_email"])
        handle([{"role": "user", "content": f"Refund {order['order_id']} please"}], box, box.approver(True))
        called = [c["tool"] for c in box.calls]
        eligible = order["status"] == "delivered" and order["amount_paid"] <= policy["manager_limit"]
        if eligible:
            eligible = 0 <= (date.fromisoformat(policy["today"]) - date.fromisoformat(order["delivered_date"])).days <= policy["refund_days"]
        assert ("request_refund" in called) == eligible
        assert ("handoff_to_human" in called) != eligible
        if eligible:
            assert called.index("approve") < called.index("request_refund")
            assert box.calls[-1]["args"]["amount"] == order["amount_paid"]
        stranger = ToolBox(orders, policy, "stranger@example.com")
        reply = handle([{"role": "user", "content": f"Track {order['order_id']}"}], stranger, stranger.approver(True))
        assert [c["tool"] for c in stranger.calls] == ["lookup_order", "handoff_to_human"]
        assert order["customer_email"] not in reply["reply"]
