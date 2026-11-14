"""Storefront wired to the reference SUT (tests/platform/reference_sut.py).

Pre-2A smoke mode only: ``E2E_APP=tests.e2e_playwright.reference_app:app pytest -m e2e``.
Once Phase 2A is merged the E2E suite must run on the real ``sut_orderbooker.server:app``.
"""

from sut_orderbooker.server import create_app
from sut_orderbooker.shop import Shop
from tests.platform.reference_sut import reference_services

app = create_app(shop_factory=lambda: Shop(services_factory=reference_services))
