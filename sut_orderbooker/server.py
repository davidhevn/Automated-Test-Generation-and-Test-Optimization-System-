"""OrderBooker web storefront (FastAPI + Jinja2) used by the Playwright E2E tests. Owner: 2B.

Run::

    uvicorn sut_orderbooker.server:app --port 8100

Pages: ``/login``, ``/products``, ``/cart``, ``/checkout``, ``/admin/orders``. Every interactive
element carries a ``data-testid`` attribute (selectors are listed in docs/CONTRACTS.md 4.10).
Business rules are never implemented here: all calls go through :class:`sut_orderbooker.shop.Shop`.

``ORDERBOOKER_TEST_MODE=1`` enables ``POST /test/reset`` and ``POST /test/flash-sale`` used by
the E2E fixtures to start every test from fresh seed data.
"""

from __future__ import annotations

import os
import secrets
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from sut_orderbooker.errors import (
    AccountLockedError,
    EmptyCartError,
    InvalidCredentialsError,
    InvalidQuantityError,
    InvalidSubtotalError,
    OrderBookerError,
    OutOfStockError,
    RefundNotAllowedError,
)
from sut_orderbooker.shop import Shop, UnknownCouponError, UnknownProductError

WEB_DIR = Path(__file__).parent / "web_ui"
SESSION_COOKIE = "ob_session"

ERROR_MESSAGES: dict[type[Exception], str] = {
    InvalidQuantityError: "Quantity must be between 1 and 100.",
    InvalidSubtotalError: "Order subtotal must be between 0.01 and 10,000.00.",
    OutOfStockError: "Not enough stock for this product.",
    EmptyCartError: "Your cart is empty.",
    UnknownProductError: "Unknown product.",
    UnknownCouponError: "Unknown coupon code.",
    RefundNotAllowedError: "Refund is not allowed for this order.",
    TimeoutError: "Payment gateway timeout - your order was not placed. Please try again.",
}


def _message(exc: Exception) -> str:
    for cls, text in ERROR_MESSAGES.items():
        if isinstance(exc, cls):
            return text
    return "Something went wrong."


def create_app(shop_factory: Callable[[], Shop] = Shop) -> FastAPI:
    """Build the storefront. ``shop_factory`` is injectable so tests can use a reference SUT."""
    app = FastAPI(title="OrderBooker", docs_url=None, redoc_url=None)
    app.state.shop_factory = shop_factory
    app.state.shop = None  # built lazily on the first request
    app.state.sessions = {}
    templates = Jinja2Templates(directory=WEB_DIR / "templates")
    app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")
    test_mode = os.environ.get("ORDERBOOKER_TEST_MODE") == "1"

    # ----------------------------------------------------------------- helpers
    def shop() -> Shop:
        if app.state.shop is None:
            app.state.shop = app.state.shop_factory()
        return app.state.shop

    def current_email(request: Request) -> str | None:
        return app.state.sessions.get(request.cookies.get(SESSION_COOKIE, ""))

    def render(request: Request, name: str, status_code: int = 200, **ctx: Any) -> HTMLResponse:
        email = current_email(request)
        account = shop().account(email) if email else None
        cart_count = sum(i.qty for i in shop().cart(email).items) if email else 0
        context = {"account": account, "cart_count": cart_count, **ctx}
        return templates.TemplateResponse(request, name, context, status_code=status_code)

    def redirect(url: str) -> RedirectResponse:
        return RedirectResponse(url, status_code=303)

    def require_login(request: Request) -> str:
        email = current_email(request)
        if email is None:
            raise HTTPException(status_code=303, headers={"Location": "/login"})
        return email

    def require_admin(request: Request) -> str:
        email = require_login(request)
        if not shop().account(email).is_admin:
            raise HTTPException(status_code=403, detail="Administrators only")
        return email

    # ----------------------------------------------------------------- system
    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/")
    def index(request: Request) -> Response:
        return redirect("/products" if current_email(request) else "/login")

    if test_mode:

        @app.post("/test/reset")
        def reset() -> dict[str, str]:
            app.state.shop = app.state.shop_factory()
            app.state.sessions.clear()
            return {"status": "reset"}

        @app.post("/test/flash-sale")
        def flash_sale(enabled: Annotated[bool, Form()]) -> dict[str, bool]:
            shop().flash_sale = enabled
            return {"flash_sale": enabled}

    # ----------------------------------------------------------------- auth
    @app.get("/login", response_class=HTMLResponse)
    def login_page(request: Request) -> HTMLResponse:
        return render(request, "login.html")

    @app.post("/login", response_class=HTMLResponse)
    def login(
        request: Request,
        email: Annotated[str, Form()],
        password: Annotated[str, Form()],
    ) -> Response:
        try:
            account = shop().login(email, password)
        except AccountLockedError:
            return render(request, "login.html", 423, locked=True, email=email)
        except (InvalidCredentialsError, KeyError):
            return render(request, "login.html", 401, error=True, email=email)
        token = secrets.token_urlsafe(16)
        app.state.sessions[token] = account.email
        response = redirect("/admin/orders" if account.is_admin else "/products")
        response.set_cookie(SESSION_COOKIE, token, httponly=True, samesite="lax")
        return response

    @app.post("/logout")
    def logout(request: Request) -> Response:
        app.state.sessions.pop(request.cookies.get(SESSION_COOKIE, ""), None)
        response = redirect("/login")
        response.delete_cookie(SESSION_COOKIE)
        return response

    # ----------------------------------------------------------------- catalogue & cart
    @app.get("/products", response_class=HTMLResponse)
    def products(request: Request, q: str = "") -> HTMLResponse:
        require_login(request)
        return render(request, "products.html", items=shop().search(q), q=q)

    @app.post("/cart/add", response_class=HTMLResponse)
    def cart_add(
        request: Request,
        sku: Annotated[str, Form()],
        qty: Annotated[str, Form()],
    ) -> Response:
        email = require_login(request)
        try:
            shop().add_to_cart(email, sku, int(qty))
        except ValueError:
            return render(
                request,
                "products.html",
                400,
                items=shop().search(),
                q="",
                error=ERROR_MESSAGES[InvalidQuantityError],
            )
        except OrderBookerError as exc:
            return render(
                request, "products.html", 400, items=shop().search(), q="", error=_message(exc)
            )
        return redirect("/cart")

    @app.post("/cart/remove")
    def cart_remove(request: Request, sku: Annotated[str, Form()]) -> Response:
        shop().remove_from_cart(require_login(request), sku)
        return redirect("/cart")

    @app.post("/cart/coupon", response_class=HTMLResponse)
    def cart_coupon(request: Request, coupon: Annotated[str, Form()] = "") -> Response:
        email = require_login(request)
        try:
            shop().set_coupon(email, coupon)
        except OrderBookerError as exc:
            return _cart_page(request, email, 400, error=_message(exc))
        return redirect("/cart")

    def _cart_page(request: Request, email: str, status: int = 200, **ctx: Any) -> HTMLResponse:
        try:
            quote = shop().quote(email)
        except OrderBookerError as exc:
            quote, ctx = None, {"error": _message(exc), **ctx}
        return render(
            request,
            "cart.html",
            status,
            cart=shop().cart(email),
            quote=quote,
            coupon=shop().coupon(email),
            products=shop().products,
            **ctx,
        )

    @app.get("/cart", response_class=HTMLResponse)
    def cart(request: Request) -> HTMLResponse:
        return _cart_page(request, require_login(request))

    # ----------------------------------------------------------------- checkout
    @app.get("/checkout", response_class=HTMLResponse)
    def checkout_page(request: Request) -> Response:
        email = require_login(request)
        if not shop().cart(email).items:
            return redirect("/cart")
        return render(
            request,
            "checkout.html",
            cart=shop().cart(email),
            quote=shop().quote(email),
            coupon=shop().coupon(email),
            products=shop().products,
        )

    @app.post("/checkout", response_class=HTMLResponse)
    def checkout(request: Request) -> Response:
        email = require_login(request)
        try:
            order = shop().checkout(email)
        except (OrderBookerError, TimeoutError) as exc:
            return _cart_page(request, email, 400, error=_message(exc))
        return render(request, "order_confirmation.html", order=order, products=shop().products)

    # ----------------------------------------------------------------- admin
    @app.get("/admin/orders", response_class=HTMLResponse)
    def admin_orders(request: Request, notice: str = "") -> HTMLResponse:
        require_admin(request)
        stock = {sku: shop().stock_of(sku) for sku in shop().products}
        return render(
            request,
            "admin_orders.html",
            orders=shop().orders_of(),
            stock=stock,
            products=shop().products,
            notice=notice,
        )

    @app.post("/admin/orders/{order_id}/refund", response_class=HTMLResponse)
    def admin_refund(request: Request, order_id: str) -> Response:
        admin = require_admin(request)
        try:
            shop().refund(order_id, admin)
        except OrderBookerError as exc:
            stock = {sku: shop().stock_of(sku) for sku in shop().products}
            return render(
                request,
                "admin_orders.html",
                400,
                orders=shop().orders_of(),
                stock=stock,
                products=shop().products,
                error=_message(exc),
            )
        return redirect(f"/admin/orders?notice=Order+{order_id}+refunded")

    return app


app = create_app()
