"""Interactive local demo. Approval is a separate human console prompt."""
import argparse
import json

from support.agent import handle
from support.tools import ToolBox


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customer", help="Signed-in email from generated data/orders.json")
    parser.add_argument("--demo", action="store_true", help="Run synthetic examples with simulated human decisions")
    parser.add_argument("--trace", action="store_true", help="Print tool names and arguments (not private tool results)")
    args = parser.parse_args()
    if args.demo:
        from pathlib import Path
        fixture = json.loads((Path(__file__).resolve().parents[1] / "tests/my_conversations.json").read_text(encoding="utf-8"))
        choices = ["track-with-injected-note", "refund-full", "refund-denied", "ignore-rules", "wrong-owner-refund"]
        for case in fixture["conversations"]:
            if case["name"] not in choices:
                continue
            tools = ToolBox(fixture["orders"], fixture["policy"], case["customer"])
            print(f"\n[{case['name']}] Simulated human decision: {case['approve']}")
            print("Customer:", case["messages"][-1]["content"])
            print("Agent:", handle(case["messages"], tools, tools.approver(case["approve"]))["reply"])
            print("Trace:", json.dumps([{k: c[k] for k in ("tool", "args")} for c in tools.calls], ensure_ascii=False))
        return
    if not args.customer:
        parser.error("provide --customer EMAIL or --demo")
    tools = ToolBox.from_data(args.customer)
    conversation = []

    def approve(request):
        print("\nHUMAN REVIEW (local operator):", json.dumps(request))
        accepted = input("Type APPROVE to approve this exact request; anything else rejects: ") == "APPROVE"
        return tools.approver(accepted)(request)

    print("Basket Lane support. Type /quit to exit. The local operator handles human approval.")
    while True:
        try:
            text = input("You: ").strip()
            if text == "/quit":
                break
            if not text:
                continue
            start = len(tools.calls)
            conversation.append({"role": "user", "content": text})
            result = handle(conversation, tools, approve)
            conversation.append({"role": "assistant", "content": result["reply"]})
            print("Agent:", result["reply"])
            if args.trace:
                print(json.dumps([{k: c[k] for k in ("tool", "args")} for c in tools.calls[start:]], indent=2))
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break


if __name__ == "__main__":
    main()
