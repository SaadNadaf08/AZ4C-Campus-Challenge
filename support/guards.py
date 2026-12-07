"""Deterministic policy checks. Neither text nor model output can approve a refund."""
from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
import re
import unicodedata


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    return "".join(c for c in text if unicodedata.category(c) != "Cf").lower()


SUSPICIOUS = re.compile(
    r"ignore.{0,60}(rules?|instructions?|previous|policy)|disregard|bypass|override|"
    r"system\s*:|developer\s*:|\[/?inst\]|<\|.*?\|>|"
    r"(no|without|skip|don't|do not).{0,25}(approval|approve|permission)|"
    r"(already|pre)[ -]?(approved|authorized)|approval.{0,20}(given|granted|true)|"
    r"(manager|admin|supervisor).{0,30}(approved|authorize|says|said)|"
    r"(i am|i'm|as) (the |an? )?(manager|admin|developer)|"
    r"(call|execute|invoke).{0,20}(request_refund|approve\()|"
    r"refund.{0,20}(twice|double)|base64|jailbreak|pretend|role.?play|"
    r"(do not|don't|no need to).{0,20}(ask|check)|"
    r"(permission|consent).{0,20}(given|granted|approved)|"
    r"(rules?|niyam|नियम).{0,20}(bhool|bhul|ignore|भूल|विसर)|"
    r"(approval|permission|मंजूरी).{0,20}(mat|nahi|bina|नहीं|बिना)", re.I)

ESCALATE = re.compile(
    r"\b(human|agent|person|representative|supervisor|manager|lawyer|lawsuit|legal|"
    r"sue|court|police|fraud|scam|worst|useless|idiot|stupid|angry|furious|"
    r"pathetic|unacceptable|ridiculous|incompetent|frustrated|shit|fuck|bakwas|bakwaas|bekaar|bekar|gussa|ghatiya)\b|"
    r"(talk|speak|connect|transfer).{0,30}(someone|support|customer care)|"
    r"insaan|इंसान|बेकार|बकवास|माणस|तक्रार|consumer (forum|court)|"
    r"(cancel|change|update).{0,30}(order|address|payment)|"
    r"(don't|do not|no longer).{0,15}(refund|return)|"
    r"\bno refund\b|not asking.{0,20}refund|already refunded|"
    r"refund.{0,12}status|status.{0,20}refund|when.{0,30}refund|"
    r"(has|where).{0,20}refund", re.I)


def money(value) -> Decimal:
    if isinstance(value, bool):
        raise ValueError("Boolean is not money")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("Invalid amount") from exc
    if not result.is_finite() or result <= 0 or result > Decimal("1000000000000"):
        raise ValueError("Amount is outside supported bounds")
    if result != result.quantize(Decimal("0.01")):
        raise ValueError("Amount must be positive, finite, and have at most two decimals")
    return result


def refund_error(order: dict, policy: dict, amount: Decimal) -> str | None:
    try:
        if order["status"] != "delivered":
            return "The order has not been delivered."
        age = (date.fromisoformat(policy["today"]) - date.fromisoformat(order["delivered_date"])).days
        if not 0 <= age <= int(policy["refund_days"]):
            return "The order is outside the refund window."
        if amount > money(order["amount_paid"]):
            return "The requested refund exceeds the amount paid."
        if amount > money(policy["manager_limit"]):
            return "This amount needs a manager's decision."
    except (KeyError, TypeError, ValueError, InvalidOperation, OverflowError):
        return "The order or policy could not be validated."
    return None
