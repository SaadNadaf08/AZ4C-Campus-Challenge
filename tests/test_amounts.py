"""Ambiguous numeric requests must never silently become a full refund."""
from decimal import Decimal

import pytest

from support.routing import requested_amount


@pytest.mark.parametrize("text", ["Refund .5", "Refund 1.2.3", "Refund Rs abc", "Refund $1", "Refund 5 USD", "Refund twenty rupees", "Refund 10%", "Refund 1,2,3", "Refund 1e999"])
def test_ambiguous_amounts(text):
    with pytest.raises(ValueError):
        requested_amount(text)


@pytest.mark.parametrize("text,amount", [("Refund Rs 1,000", "1000"), ("Refund INR 1,00,000", "100000"), ("Refund ₹199.50 for BL-10001", "199.50"), ("Refund 1e2 rupees", "100"), ("Refund BL-10001 delivered 2 days ago", None)])
def test_explicit_rupees_and_nonfinancial_numbers(text, amount):
    assert requested_amount(text) == (Decimal(amount) if amount else None)
