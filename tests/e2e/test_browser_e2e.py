"""Automated Playwright Browser E2E Suite for TenderForge."""

from __future__ import annotations

import os
import time
import urllib.request
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api")

BASE_URL = os.environ.get("TENDERFORGE_E2E_URL", "http://127.0.0.1:8000")
SCREENSHOT_DIR = Path("docs/testing/browser-screenshots")


def _server_reachable() -> bool:
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"{BASE_URL}/health", timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _server_reachable(),
    reason=f"Live TenderForge server not reachable at {BASE_URL}",
)


def test_full_browser_e2e_auth_navigation_and_responsive():
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    unique_email = f"e2e_{int(time.time())}@tenderforge-qa.com"

    with playwright.sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-proxy-server"])
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        page_errors: list[str] = []
        server_5xx: list[str] = []
        unauth_401: list[str] = []

        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on(
            "response",
            lambda resp: (
                server_5xx.append(f"{resp.status} {resp.url}")
                if resp.status >= 500
                else (
                    unauth_401.append(resp.url)
                    if resp.status == 401 and "/auth/login" not in resp.url
                    else None
                )
            ),
        )

        # 1. Initial load: zero 401s and zero page errors
        page.goto(BASE_URL, wait_until="networkidle", timeout=20000)
        assert "TenderForge" in page.title()
        assert len(unauth_401) == 0, f"Unexpected 401 on initial load: {unauth_401}"
        page.screenshot(path=str(SCREENSHOT_DIR / "01_login_desktop.png"))

        # 2. Invalid login shows error; switching tabs clears error
        page.fill("#login-email", "invalid@tenderforge-qa.com")
        page.fill("#login-password", "WrongPass123!")
        page.click('button[type="submit"]')
        page.wait_for_selector('[role="alert"]', timeout=10000)

        page.get_by_role("button", name="Register Organization").click()
        assert page.locator('[role="alert"]').count() == 0

        # 3. Register fresh Admin user -> immediate authenticated session (zero 401 burst!)
        page.fill("#reg-fullname", "E2E QA Admin")
        page.fill("#reg-email", unique_email)
        page.fill("#reg-password", "BrowserQA2026!")
        page.select_option("#reg-role", "Admin")
        page.fill("#reg-org", "E2E QA Organization")
        page.get_by_role("button", name="Register Account").click()

        page.wait_for_selector("text=Operational Overview", timeout=15000)
        page.wait_for_timeout(1200)
        assert len(unauth_401) == 0, f"Unexpected 401 after registration: {unauth_401}"
        page.screenshot(path=str(SCREENSHOT_DIR / "02_dashboard_desktop.png"))

        # 4. Reload persistence preserves authenticated session
        page.reload(wait_until="networkidle", timeout=20000)
        page.wait_for_selector("text=Operational Overview", timeout=15000)

        # 5. Previously blank views must all render non-empty <main> content
        views_to_check = [
            ("Portfolio", "Portfolio Intelligence", "03_portfolio_intelligence.png"),
            ("Bid Readiness", "No active tender selected", None),
            ("Bid Outcomes", "Bid Outcomes", None),
            ("Integrations", "Enterprise Integrations", None),
            ("Governance & Audit", "Enterprise Governance", "04_governance_admin.png"),
            ("Operational Readiness", "Operational & Release Readiness", "05_operational_readiness.png"),
            ("Document Intelligence", "Tender Analysis", None),
        ]
        for nav_label, expected_text, shot_name in views_to_check:
            page.locator("aside").get_by_role("button", name=nav_label, exact=True).click()
            page.wait_for_selector(f"main >> text={expected_text}", timeout=10000)
            main_text = page.locator("main").inner_text().strip()
            assert len(main_text) > 20, f"View '{nav_label}' rendered empty main"
            if shot_name:
                page.screenshot(path=str(SCREENSHOT_DIR / shot_name))

        # 6. Responsive viewports check (1366x768, 768x1024, 390x844)
        for vp_name, vp in [
            ("laptop", {"width": 1366, "height": 768}),
            ("tablet", {"width": 768, "height": 1024}),
            ("mobile", {"width": 390, "height": 844}),
        ]:
            page.set_viewport_size(vp)
            page.wait_for_timeout(300)
            overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
            assert not overflow, f"Horizontal overflow on {vp_name} viewport"
        page.screenshot(path=str(SCREENSHOT_DIR / "06_mobile_view.png"))

        # 7. Sign Out resets back to clean Sign In tab
        page.set_viewport_size({"width": 1440, "height": 900})
        page.locator("header button[aria-haspopup='menu']").click()
        page.get_by_role("button", name="Sign Out").click()
        page.wait_for_selector("#login-email", timeout=10000)

        assert len(page_errors) == 0, f"Uncaught page errors: {page_errors}"
        assert len(server_5xx) == 0, f"5xx responses observed: {server_5xx}"
        browser.close()
