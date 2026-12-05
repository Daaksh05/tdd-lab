"""Tests for wallet storage and atomic transfers."""

import pytest

from campuspay.exceptions import (
    AccountNotFoundError,
    DuplicateAccountError,
    InsufficientFundsError,
)
from campuspay.wallet import Wallet


def test_add_and_get_wallet(empty_repo):
    empty_repo.add_wallet(Wallet("test.student", 3000, "standard"))

    assert empty_repo.get_wallet("test.student").balance_cents == 3000
    assert empty_repo.count() == 1


def test_add_duplicate_wallet_raises(empty_repo):
    empty_repo.add_wallet(Wallet("dup.student", 1000))

    with pytest.raises(DuplicateAccountError):
        empty_repo.add_wallet(Wallet("dup.student", 2000))


def test_get_nonexistent_wallet_raises(empty_repo):
    with pytest.raises(AccountNotFoundError):
        empty_repo.get_wallet("unknown.student")


def test_transfer_success(funded_repo):
    funded_repo.transfer("alice.epita", "bob.epita", 1500)

    assert funded_repo.get_wallet("alice.epita").balance_cents == 3500
    assert funded_repo.get_wallet("bob.epita").balance_cents == 3500


def test_transfer_insufficient_funds_leaves_balances_untouched(funded_repo):
    with pytest.raises(InsufficientFundsError):
        funded_repo.transfer("bob.epita", "alice.epita", 9999)

    assert funded_repo.get_wallet("bob.epita").balance_cents == 2000
    assert funded_repo.get_wallet("alice.epita").balance_cents == 5000


@pytest.mark.parametrize("amount_cents", [-500, 0])
def test_transfer_nonpositive_amount_raises(funded_repo, amount_cents):
    with pytest.raises(ValueError, match="positive"):
        funded_repo.transfer("alice.epita", "bob.epita", amount_cents)


def test_transfer_to_self_raises(funded_repo):
    with pytest.raises(ValueError, match="same"):
        funded_repo.transfer("alice.epita", "alice.epita", 500)


@pytest.mark.parametrize(
    "from_id, to_id",
    [
        ("ghost.user", "alice.epita"),
        ("alice.epita", "ghost.user"),
    ],
)
def test_transfer_unknown_account_raises(funded_repo, from_id, to_id):
    with pytest.raises(AccountNotFoundError):
        funded_repo.transfer(from_id, to_id, 500)
