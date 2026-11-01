from __future__ import annotations

import importlib
import inspect

import pytest

# (module, callable path inside the module, call arguments) — docs/CONTRACTS.md section 4.4
FUNCTION_STUBS = [
    ("sut_orderbooker.pricing_engine", "validate_quantity", (1,)),
    ("sut_orderbooker.pricing_engine", "validate_subtotal", (10.0,)),
    ("sut_orderbooker.pricing_engine", "calculate_discount", ("GOLD", "VIP20", False)),
    ("sut_orderbooker.pricing_engine", "calculate_tax", (100.0,)),
    ("sut_orderbooker.pricing_engine", "calculate_shipping", ("GOLD", 100.0)),
    ("sut_orderbooker.pricing_engine", "price_order", (10.0, 1, "GOLD", "NONE", False)),
]

METHOD_STUBS = [
    ("sut_orderbooker.inventory_service", "InventoryService", "reserve", ("sku", 1)),
    ("sut_orderbooker.inventory_service", "InventoryService", "release", ("sku", 1)),
    ("sut_orderbooker.inventory_service", "InventoryService", "restock", ("sku", 1)),
    ("sut_orderbooker.inventory_service", "InventoryService", "stock_of", ("sku",)),
    ("sut_orderbooker.checkout_controller", "CheckoutController", "checkout", (None, None, None)),
    ("sut_orderbooker.auth_service", "AuthService", "login", ("a@b.c", "pw")),
    ("sut_orderbooker.auth_service", "AuthService", "register", ("a@b.c", "pw")),
    ("sut_orderbooker.refund_service", "RefundService", "refund", ("o1", 1.0, "admin")),
]

ERRORS = {
    "sut_orderbooker.pricing_engine": ["InvalidQuantityError", "InvalidSubtotalError"],
    "sut_orderbooker.inventory_service": ["OutOfStockError"],
    "sut_orderbooker.checkout_controller": ["EmptyCartError"],
    "sut_orderbooker.auth_service": ["AccountLockedError", "InvalidCredentialsError"],
    "sut_orderbooker.refund_service": ["RefundNotAllowedError"],
}


@pytest.mark.parametrize(("module", "name", "args"), FUNCTION_STUBS)
def test_function_stub_exists_and_is_not_implemented_yet(module, name, args):
    fn = getattr(importlib.import_module(module), name)
    assert callable(fn)
    with pytest.raises(NotImplementedError):
        fn(*args)


@pytest.mark.parametrize(("module", "cls", "method", "args"), METHOD_STUBS)
def test_method_stub_exists_and_is_not_implemented_yet(module, cls, method, args):
    instance = getattr(importlib.import_module(module), cls)()
    with pytest.raises(NotImplementedError):
        getattr(instance, method)(*args)


@pytest.mark.parametrize(("module", "names"), ERRORS.items())
def test_error_classes_are_importable_from_their_module(module, names):
    mod = importlib.import_module(module)
    for name in names:
        err = getattr(mod, name)
        assert inspect.isclass(err) and issubclass(err, Exception)


def test_all_errors_share_one_base_class():
    from sut_orderbooker.errors import OrderBookerError

    for module, names in ERRORS.items():
        mod = importlib.import_module(module)
        for name in names:
            assert issubclass(getattr(mod, name), OrderBookerError)


def test_order_price_dataclass_fields_match_contract():
    from dataclasses import fields

    from sut_orderbooker.pricing_engine import OrderPrice

    assert [f.name for f in fields(OrderPrice)] == [
        "subtotal",
        "discount_rate",
        "discount_amount",
        "tax",
        "shipping",
        "total",
    ]
