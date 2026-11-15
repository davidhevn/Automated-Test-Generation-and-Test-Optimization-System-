"""Playwright E2E fixtures: start the OrderBooker storefront once, reset its data before each test.

Environment variables:

* ``E2E_APP``      - uvicorn app path (default ``sut_orderbooker.server:app``). Before Phase 2A
                     lands, ``tests.e2e_playwright.reference_app:app`` runs the storefront on the
                     contract-correct reference SUT.
* ``E2E_BASE_URL`` - use an already running server instead of starting one.
* ``HEADED=1``     - show the browser; ``SLOWMO=<ms>`` slows every action down (for demos).
* ``FAULTS``       - passed through to the server, e.g. ``FAULTS=F14``.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
expect.set_options(timeout=5_000)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_until_healthy(url: str, proc: subprocess.Popen, timeout: float = 20.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"storefront exited early with code {proc.returncode}")
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=1) as r:
                if r.status == 200:
                    return
        except (urllib.error.URLError, ConnectionError):
            time.sleep(0.1)
    raise RuntimeError(f"storefront not healthy after {timeout}s: {url}")


def _post(url: str) -> None:
    req = urllib.request.Request(url, method="POST", data=b"")
    with urllib.request.urlopen(req, timeout=5):
        pass


@pytest.fixture(scope="session")
def base_url() -> Iterator[str]:
    external = os.environ.get("E2E_BASE_URL")
    if external:
        yield external.rstrip("/")
        return
    port = _free_port()
    url = f"http://127.0.0.1:{port}"
    app = os.environ.get("E2E_APP", "sut_orderbooker.server:app")
    env = os.environ | {"ORDERBOOKER_TEST_MODE": "1", "PYTHONPATH": str(ROOT)}
    cmd = [sys.executable, "-m", "uvicorn", app, "--port", str(port), "--log-level", "warning"]
    proc = subprocess.Popen(cmd, cwd=ROOT, env=env)
    try:
        _wait_until_healthy(url, proc)
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    with sync_playwright() as p:
        b = p.chromium.launch(
            headless=os.environ.get("HEADED") != "1",
            slow_mo=int(os.environ.get("SLOWMO", "0")),
        )
        yield b
        b.close()


@pytest.fixture
def page(browser: Browser, base_url: str) -> Iterator[Page]:
    _post(f"{base_url}/test/reset")  # fresh seed data + no sessions for every test
    context = browser.new_context()
    pg = context.new_page()
    pg.set_default_timeout(5_000)
    yield pg
    context.close()


@pytest.fixture
def set_flash_sale(base_url: str):
    def _set(enabled: bool) -> None:
        data = f"enabled={'true' if enabled else 'false'}".encode()
        req = urllib.request.Request(f"{base_url}/test/flash-sale", method="POST", data=data)
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
        with urllib.request.urlopen(req, timeout=5):
            pass

    return _set
