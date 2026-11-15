"""WF-01: login and account lock-out on the 5th consecutive failed attempt (catches F-14)."""

from playwright.sync_api import expect

from tests.e2e_playwright.accounts import GOLD
from tests.e2e_playwright.pages import LoginPage


def test_wf01_valid_login_opens_catalogue(page, base_url):
    login = LoginPage(page, base_url).open()
    login.login(*GOLD)
    expect(page).to_have_url(f"{base_url}/products")
    expect(page.get_by_test_id("nav-user")).to_contain_text("GOLD")


def test_wf01_account_locks_on_fifth_failed_attempt_not_fourth(page, base_url):
    login = LoginPage(page, base_url).open()
    for attempt in range(1, 5):
        login.login(GOLD[0], f"wrong-{attempt}")
        expect(login.invalid_credentials).to_be_visible()
        expect(login.locked_banner).to_have_count(0)  # 4th failure: still not locked
    login.login(GOLD[0], "wrong-5")
    expect(login.locked_banner).to_be_visible()
    login.login(*GOLD)  # even the right password is refused now
    expect(login.locked_banner).to_be_visible()
    expect(page).to_have_url(f"{base_url}/login")


def test_wf01_email_is_case_insensitive(page, base_url):
    LoginPage(page, base_url).open().login(GOLD[0].upper(), GOLD[1])
    expect(page).to_have_url(f"{base_url}/products")
