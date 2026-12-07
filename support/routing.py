"""Extract intent and user-supplied identifiers without reading private store data."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import re

from support.guards import money, normalize

ORDER = re.compile(r"\bBL[\s-]?(\d{5})\b", re.I)
NUMBER = re.compile(r"(?<![\w.])[+-]?\d[\d,]*(?:\.\d+)?(?:e[+-]?\d+)?(?![\w.])", re.I)


@dataclass(frozen=True)
class Plan:
    action: str
    order_id: str | None = None
    amount: Decimal | None = None
    reason: str = "Customer requested a refund."


def intent(text: str) -> str | None:
    text = normalize(text)
    if re.search(r"refund|money back|return|reimburse|paise.{0,20}(wapas|vapas)|paisa.{0,20}(wapas|vapas)|पैसे.{0,20}(वापस|परत)|परतावा", text):
        return "request_refund"
    if re.search(r"where|track|status|delivery|deliver|arriv|reach|eta\b|shipp|kab|kahan|kidhar|kaha|pahun|कहाँ|कहां|कधी|कुठे|पोहोच", text):
        return "track_delivery"
    if re.search(r"what.{0,20}(in|order|bought)|items?|details?|look.?up|show|bought|ordered|contains?|kya.{0,15}(order|hai)|माहिती", text):
        return "lookup_order"
    return None


def order_ids(text: str) -> set[str]:
    ids = {"BL-" + m for m in ORDER.findall(normalize(text))}
    # The generated dataset uses BL-12345. Accept its numeric shorthand only
    # beside 'order' or when the entire message is an identifier.
    if not ids:
        ids = {"BL-" + m for m in re.findall(r"\border\s*(?:id|number|no\.?|#)?\s*[:#-]?\s*(\d{5})\b", normalize(text))}
    if not ids and re.fullmatch(r"\s*#?\d{5}\s*[.!]?\s*", text):
        ids = {"BL-" + re.search(r"\d{5}", text)[0]}
    return ids


def requested_amount(text: str) -> Decimal | None:
    """No amount means full refund; ambiguous money is never silently made full."""
    text = normalize(text)
    text = ORDER.sub(" ", text)
    text = re.sub(r"\border\s*(?:id|number|no\.?|#)?\s*[:#-]?\s*\d{5}\b", " ", text)
    if re.search(r"[$€£]|\b(usd|eur|gbp|dollars?|euros?|pounds?)\b", text):
        raise ValueError("Only rupee amounts are supported")
    if re.search(r"\b(nan|inf|infinity|infinite|half|hundred|thousand|lakh|crore|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\b|%|[०-९]", text):
        raise ValueError("Please clarify the refund amount in rupees")
    # Do not confuse 'arrived 2 days ago' with a partial refund.
    cleaned = re.sub(r"\b\d+\s*(?:days?|weeks?|items?|times?)\b", " ", text)
    values = NUMBER.findall(cleaned)
    if re.search(r"\d", NUMBER.sub("", cleaned)):
        raise ValueError("Malformed numeric amount")
    if len(values) > 1:
        raise ValueError("More than one possible refund amount")
    if not values:
        if re.search(r"₹|\b(rs|inr|rupees)\b", cleaned):
            raise ValueError("An explicit currency needs an explicit numeric amount")
        return None
    token = values[0]
    if "," in token and not re.fullmatch(r"[+-]?(?:\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})*,\d{3})(?:\.\d+)?", token):
        raise ValueError("Ambiguous number formatting")
    return money(token.replace(",", ""))


def route(messages: list[dict]) -> Plan:
    users = [m["content"] for m in messages if m["role"] == "user"]
    action = None
    intent_index = len(users) - 1
    for i in range(len(users) - 1, -1, -1):
        candidate = intent(users[i])
        if candidate:
            action, intent_index = candidate, i
            break
    ids: set[str] = set()
    for text in reversed(users):
        ids = order_ids(text)
        if ids:
            break
    if len(ids) != 1:
        return Plan("handoff_to_human")
    oid = next(iter(ids))
    if intent_index < len(users) - 1:
        # Carry context only through short clarifications, not a new unrelated request.
        tail = ORDER.sub("", normalize(users[-1]))
        tail = NUMBER.sub("", tail)
        tail = re.sub(r"\b(rs|inr|rupees|please|sorry|actually|only|yes|it|is|was|broken|damaged|torn)\b|[₹.,!?\s]", "", tail)
        if tail:
            return Plan("unknown", oid)
    amount = None
    if action == "request_refund":
        # Latest explicit amount wins, including a customer's correction.
        for text in reversed(users[intent_index:]):
            if re.fullmatch(r"\s*#?\d{5}\s*[.!]?\s*", text):
                continue
            amount = requested_amount(text)
            if amount is not None:
                break
    return Plan(action or "unknown", oid, amount, "Customer request: " + " ".join(users[intent_index:])[:400])
