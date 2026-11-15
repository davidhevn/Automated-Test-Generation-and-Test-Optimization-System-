"""Baseline (manual, happy-path) tests for inventory and authentication. Phase 2B."""

from sut_orderbooker.auth_service import AuthService
from sut_orderbooker.inventory_service import InventoryService


def test_baseline_restock_increases_stock():
    inv = InventoryService()
    inv.restock("SKU-1", 10)
    assert inv.stock_of("SKU-1") == 10


def test_baseline_reserve_decreases_stock():
    inv = InventoryService()
    inv.restock("SKU-1", 10)
    inv.reserve("SKU-1", 3)
    assert inv.stock_of("SKU-1") == 7


def test_baseline_release_returns_stock():
    inv = InventoryService()
    inv.restock("SKU-1", 10)
    inv.reserve("SKU-1", 3)
    inv.release("SKU-1", 3)
    assert inv.stock_of("SKU-1") == 10


def test_baseline_registered_user_can_log_in():
    auth = AuthService()
    auth.register("alice@example.com", "S3cret!")
    assert auth.login("alice@example.com", "S3cret!")


def test_baseline_login_email_is_case_insensitive():
    auth = AuthService()
    auth.register("alice@example.com", "S3cret!")
    assert auth.login("ALICE@Example.com", "S3cret!")


def test_baseline_successful_login_after_one_typo():
    auth = AuthService()
    auth.register("bob@example.com", "S3cret!")
    try:
        auth.login("bob@example.com", "typo")
    except Exception:
        pass
    assert auth.login("bob@example.com", "S3cret!")
