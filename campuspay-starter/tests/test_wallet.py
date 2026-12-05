"""Cycle 1 tests for wallet validation and discounts."""

import pytest

from campuspay.exceptions import InvalidProfileError, NegativeBalanceError
from campuspay.wallet import Wallet, calculate_discount


def test_wallet_creation_valid():
    wallet = Wallet(student_id="charlie.epita", balance_cents=1500)

    assert wallet.student_id == "charlie.epita"
    assert wallet.balance_cents == 1500
    assert wallet.profile == "standard"


def test_wallet_creation_negative_balance_raises():
    with pytest.raises(NegativeBalanceError):
        Wallet(student_id="bad.student", balance_cents=-500)


def test_wallet_creation_invalid_profile_raises():
    with pytest.raises(InvalidProfileError):
        Wallet(student_id="bad.profile", balance_cents=1000, profile="vip")


@pytest.mark.parametrize(
    "amount_cents, profile, expected_discount",
    [
        (1000, "boursier", 200),
        (1555, "boursier", 311),
        (1000, "standard", 0),
        (0, "boursier", 0),
        (0, "standard", 0),
    ],
)
def test_calculate_discount_valid(amount_cents, profile, expected_discount):
    assert calculate_discount(amount_cents, profile) == expected_discount


def test_calculate_discount_negative_amount_raises():
    with pytest.raises(ValueError, match="negative"):
        calculate_discount(-100, "standard")


def test_calculate_discount_invalid_profile_raises():
    with pytest.raises(InvalidProfileError):
        calculate_discount(1000, "alumni")
