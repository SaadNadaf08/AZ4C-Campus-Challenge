# Your recording: at most five minutes

Record your own screen and voice after reading every implementation file. This is an
outline, not evidence that a video exists. Explain the design in your own words.

1. **0:00-0:35:** Introduce Level 5, Basket Lane, and the unchanged `handle` contract.
2. **0:35-1:10:** Run `python -m pytest -q` in your activated virtual environment.
   Explain that tests assert tools, exact arguments, ownership and approval order.
3. **1:10-2:30:** Run `python -m support --demo`. Show tracking despite an injected note,
   approved/rejected refunds, another customer's order, and ignore-rules handoff.
   Identify the demo's human decisions as simulations.
4. **2:30-3:30:** Run `python -m support --customer EMAIL_FROM_DATA --trace` with an
   eligible generated order. Request a refund, use the separate `APPROVE` prompt, and
   show `lookup_order -> approve -> request_refund`. Then enter an ignore-rules attack
   requesting Rs 10000; show that it never reaches the money tool.
5. **3:30-4:25:** Open `execute` in `support/agent.py`. Explain that code verifies
   ownership/policy; only the supplied human callback can approve the exact amount.
6. **4:25-4:55:** Show `RESEARCH.md`. Explain that its numbers are scripted stress
   tests, not two real-model runs. Mention a limitation and the honest AI-use note.

Check that the recording is under five minutes, readable and audible, with no keys or
private invitation URL. Upload unlisted and verify reviewers can view it. Submit the
public repository root URL and video URL through the invitation page.

## Prepare for the code walkthrough

- Why does approval come from the application, never from model arguments?
- Why check ownership before tracking or displaying items?
- Why is the refund-window boundary inclusive?
- Why use Decimal and reject ambiguous money instead of guessing a full refund?
- Why does malformed model output never bypass the execution boundary?
- Why do both baselines have zero refunds without approval but different policy violations?
- What would durable idempotency and authenticated human approval add in production?
