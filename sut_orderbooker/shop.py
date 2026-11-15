"""Shop facade: the only place where the web storefront talks to the OrderBooker SUT. Owner: 2B.

The web layer (``server.py``) never calls SUT modules directly; it calls ``Shop``. All wiring
assumptions about Phase 2A constructors live in :func:`build_services` (docs/CONTRACTS.md 4.10),
so adapting to the final 2A implementation is a one-function change.

Pricing of a cart re-uses the SUT rule: ``price_order(unit_price=<cart subtotal>, qty=1, ...)``,
i.e. discount, tax and shipping are computed on the whole cart.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from types import ModuleType
from typing import Any

from sut_orderbooker.checkout_controller import Cart, CartItem
from sut_orderbooker.errors import (
    EmptyCartError,
    InvalidQuantityError,
    OrderBookerError,
    OutOfStockError,
    RefundNotAllowedError,
)


class UnknownProductError(OrderBookerError):
    """The SKU is not in the catalogue."""


class UnknownCouponError(OrderBookerError):
    """The coupon code does not exist."""


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    price: float


@dataclass(frozen=True)
class Account:
    email: str
    password: str
    tier: str
    is_admin: bool = False


@dataclass
class WebUser:
    """User object handed to ``CheckoutController.checkout`` (assumption, CONTRACTS 4.10)."""

    email: str
    tier: str
    coupon: str = "NONE"
    is_flash_sale: bool = False


@dataclass
class OrderRecord:
    order_id: str
    email: str
    items: list[CartItem]
    price: Any  # pricing_engine.OrderPrice
    status: str
    created_at: datetime


class FakePaymentGateway:
    """Deterministic payment gateway. ``fail_next_with_timeout`` simulates a gateway timeout."""

    def __init__(self) -> None:
        self.charges: list[tuple[float, str]] = []
        self.fail_next_with_timeout = False
        self._ids = itertools.count(1)

    def charge(self, amount: float, idempotency_key: str) -> str:
        if self.fail_next_with_timeout:
            self.fail_next_with_timeout = False
            raise TimeoutError("payment gateway timeout")
        self.charges.append((amount, idempotency_key))
        return f"TX-{next(self._ids):05d}"


CATALOG: tuple[Product, ...] = (
    Product("SKU-1", "Wireless Mouse", 25.00),
    Product("SKU-2", "Mechanical Keyboard", 89.00),
    Product("SKU-3", "USB-C Hub", 45.50),
    Product("SKU-4", "27-inch Monitor", 199.00),
    Product("SKU-5", "Laptop Stand", 35.00),
)
INITIAL_STOCK = 150  # >= 100 so the BVA quantity 100 can always be ordered

SEED_ACCOUNTS: tuple[Account, ...] = (
    Account("standard@orderbooker.test", "Standard#123", "STANDARD"),
    Account("silver@orderbooker.test", "Silver#123", "SILVER"),
    Account("gold@orderbooker.test", "Gold#123", "GOLD"),
    Account("admin@orderbooker.test", "Admin#123", "STANDARD", is_admin=True),
)


@dataclass
class Services:
    pricing: ModuleType | Any  # module exposing the pricing_engine functions
    auth: Any
    inventory: Any
    checkout: Any
    refunds: Any
    gateway: Any = field(default_factory=FakePaymentGateway)


def build_services() -> Services:
    """Wire the real SUT. ASSUMPTIONS for Phase 2A are listed in docs/CONTRACTS.md 4.10."""
    from sut_orderbooker import pricing_engine
    from sut_orderbooker.auth_service import AuthService
    from sut_orderbooker.checkout_controller import CheckoutController
    from sut_orderbooker.inventory_service import InventoryService
    from sut_orderbooker.refund_service import RefundService

    inventory = InventoryService()
    checkout = CheckoutController(inventory=inventory)
    return Services(
        pricing=pricing_engine,
        auth=AuthService(),
        inventory=inventory,
        checkout=checkout,
        refunds=RefundService(checkout=checkout, inventory=inventory),
    )


class Shop:
    """Storefront state (catalogue, carts, coupons, orders) on top of the SUT services."""

    def __init__(
        self,
        services_factory: Callable[[], Services] = build_services,
        clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        self.services = services_factory()
        self.clock = clock
        self.flash_sale = False
        self.accounts = {a.email.lower(): a for a in SEED_ACCOUNTS}
        self.products = {p.sku: p for p in CATALOG}
        self._carts: dict[str, Cart] = {}
        self._coupons: dict[str, str] = {}
        self.orders: dict[str, OrderRecord] = {}
        for account in SEED_ACCOUNTS:
            self.services.auth.register(account.email, account.password)
        for product in CATALOG:
            self.services.inventory.restock(product.sku, INITIAL_STOCK)

    # ----------------------------------------------------------------- auth
    def login(self, email: str, password: str) -> Account:
        """Delegates lock-out and credential checks to ``AuthService.login``."""
        self.services.auth.login(email, password)
        return self.accounts[email.strip().lower()]

    def account(self, email: str) -> Account:
        return self.accounts[email.lower()]

    # ----------------------------------------------------------------- catalogue
    def search(self, query: str = "") -> list[tuple[Product, int]]:
        q = query.strip().lower()
        return [
            (p, self.services.inventory.stock_of(p.sku))
            for p in CATALOG
            if not q or q in p.name.lower() or q in p.sku.lower()
        ]

    def stock_of(self, sku: str) -> int:
        return self.services.inventory.stock_of(sku)

    # ----------------------------------------------------------------- cart
    def cart(self, email: str) -> Cart:
        return self._carts.setdefault(email.lower(), Cart())

    def add_to_cart(self, email: str, sku: str, qty: int) -> None:
        product = self.products.get(sku)
        if product is None:
            raise UnknownProductError(sku)
        cart = self.cart(email)
        line = next((i for i in cart.items if i.sku == sku), None)
        new_qty = (line.qty if line else 0) + qty
        self.services.pricing.validate_quantity(qty)
        self.services.pricing.validate_quantity(new_qty)
        if new_qty > self.stock_of(sku):
            raise OutOfStockError(sku)
        if line:
            line.qty = new_qty
        else:
            cart.items.append(CartItem(sku=sku, unit_price=product.price, qty=qty))

    def remove_from_cart(self, email: str, sku: str) -> None:
        cart = self.cart(email)
        cart.items = [i for i in cart.items if i.sku != sku]

    def set_coupon(self, email: str, coupon: str) -> None:
        code = (coupon or "NONE").strip().upper() or "NONE"
        if code not in self.services.pricing.COUPONS:
            raise UnknownCouponError(code)
        self._coupons[email.lower()] = code

    def coupon(self, email: str) -> str:
        return self._coupons.get(email.lower(), "NONE")

    def quote(self, email: str) -> Any | None:
        """Price breakdown of the cart (``OrderPrice``) or ``None`` for an empty cart."""
        cart = self.cart(email)
        if not cart.items:
            return None
        subtotal = round(sum(i.unit_price * i.qty for i in cart.items), 2)
        return self.services.pricing.price_order(
            subtotal, 1, self.account(email).tier, self.coupon(email), self.flash_sale
        )

    # ----------------------------------------------------------------- orders
    def checkout(self, email: str) -> OrderRecord:
        cart = self.cart(email)
        if not cart.items:
            raise EmptyCartError("cart is empty")
        price = self.quote(email)
        user = WebUser(email, self.account(email).tier, self.coupon(email), self.flash_sale)
        order = self.services.checkout.checkout(cart, user, self.services.gateway)
        record = OrderRecord(
            order_id=order.order_id,
            email=email.lower(),
            items=[CartItem(i.sku, i.unit_price, i.qty) for i in cart.items],
            price=price,
            status=order.status,
            created_at=self.clock(),
        )
        self.orders[record.order_id] = record
        self._carts[email.lower()] = Cart()
        self._coupons.pop(email.lower(), None)
        return record

    def orders_of(self, email: str | None = None) -> list[OrderRecord]:
        rows = [o for o in self.orders.values() if email is None or o.email == email.lower()]
        return sorted(rows, key=lambda o: o.created_at, reverse=True)

    def refund(self, order_id: str, admin_email: str) -> OrderRecord:
        record = self.orders.get(order_id)
        if record is None:
            raise RefundNotAllowedError(f"unknown order {order_id}")
        self.services.refunds.refund(order_id, record.price.total, admin_email)
        record.status = "REFUNDED"
        return record


__all__ = [
    "CATALOG",
    "INITIAL_STOCK",
    "SEED_ACCOUNTS",
    "Account",
    "FakePaymentGateway",
    "InvalidQuantityError",
    "OrderRecord",
    "Product",
    "Services",
    "Shop",
    "UnknownCouponError",
    "UnknownProductError",
    "WebUser",
    "build_services",
]
