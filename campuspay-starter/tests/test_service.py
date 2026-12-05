"""Tests for payment orchestration and mocked notifications."""

from types import SimpleNamespace

import pytest
import requests

from campuspay.exceptions import (
    InsufficientFundsError,
    MissingApiKeyError,
    NotificationFailedError,
)
from campuspay.service import PaymentService


def unexpected_post(*args, **kwargs):
    pytest.fail("No notification request should be made")


def test_notification_missing_api_key_raises(monkeypatch, empty_repo):
    monkeypatch.delenv("CAMPUSPAY_API_KEY", raising=False)
    monkeypatch.setattr(requests, "post", unexpected_post)
    service = PaymentService(empty_repo)

    with pytest.raises(MissingApiKeyError):
        service.send_payment_notification("alice.epita", 1000, "Coffee")


def test_notification_success_mocked(monkeypatch, empty_repo):
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_secret_key_123")
    service = PaymentService(empty_repo)

    def fake_post(url, headers, json, timeout):
        assert url == service.notification_url
        assert headers["Authorization"] == "Bearer test_secret_key_123"
        assert json == {
            "student_id": "alice.epita",
            "amount_cents": 1500,
            "message": "Cafeteria lunch",
        }
        assert timeout == 5.0
        return SimpleNamespace(status_code=200)

    monkeypatch.setattr(requests, "post", fake_post)

    assert service.send_payment_notification(
        "alice.epita", 1500, "Cafeteria lunch"
    ) is True


def test_notification_network_failure_handled(monkeypatch, empty_repo):
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")

    def fake_post(*args, **kwargs):
        raise requests.exceptions.ConnectionError("DNS failure: host unreachable")

    monkeypatch.setattr(requests, "post", fake_post)
    service = PaymentService(empty_repo)

    with pytest.raises(NotificationFailedError, match="Failed to reach notification gateway"):
        service.send_payment_notification("alice.epita", 1500, "Cafeteria lunch")


def test_notification_http_500_raises(monkeypatch, empty_repo):
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    monkeypatch.setattr(
        requests, "post", lambda *args, **kwargs: SimpleNamespace(status_code=500)
    )
    service = PaymentService(empty_repo)

    with pytest.raises(NotificationFailedError, match="500"):
        service.send_payment_notification("alice.epita", 500, "Coffee")


def test_pay_with_discount_success(monkeypatch, funded_repo):
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    notifications = []

    def fake_post(url, headers, json, timeout):
        notifications.append(json)
        return SimpleNamespace(status_code=200)

    monkeypatch.setattr(requests, "post", fake_post)
    service = PaymentService(funded_repo)

    assert service.pay_with_discount("alice.epita", 1000, "Algorithms Book") == 800
    assert funded_repo.get_wallet("alice.epita").balance_cents == 4200
    assert len(notifications) == 1
    assert notifications[0]["student_id"] == "alice.epita"
    assert notifications[0]["amount_cents"] == 800


def test_pay_with_discount_insufficient_funds_raises(monkeypatch, funded_repo):
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    monkeypatch.setattr(requests, "post", unexpected_post)
    service = PaymentService(funded_repo)

    with pytest.raises(InsufficientFundsError):
        service.pay_with_discount("bob.epita", 5000, "Computer monitor")

    assert funded_repo.get_wallet("bob.epita").balance_cents == 2000
