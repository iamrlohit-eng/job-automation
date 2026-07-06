from __future__ import annotations

import logging
import time
from typing import Tuple

from playwright.sync_api import Browser, BrowserContext, sync_playwright

from config import LOGIN_TIMEOUT_SECONDS, SESSION_PATH

logger = logging.getLogger("job_automation.linkedin")


def _is_linkedin_authenticated(page: object) -> bool:
    """Return True when the current LinkedIn page exposes authenticated navigation."""
    try:
        current_url = (page.url or "").lower()
        if "/login" in current_url or "/checkpoint" in current_url or "/signup" in current_url:
            return False

        selectors = [
            "a[href='/feed/']",
            "a[href='/mynetwork/']",
            "button[aria-label*='Me' i]",
            "button[data-test-id='nav-settings__dropdown-trigger']",
        ]
        for selector in selectors:
            if page.locator(selector).count() > 0 and page.locator(selector).first.is_visible():
                return True

        body_text = page.locator("body").inner_text()
        return any(marker in body_text for marker in ["Home", "My Network", "Notifications", "Messaging"])
    except Exception as exc:  # noqa: BLE001
        logger.debug("Unable to validate LinkedIn authentication state: %s", exc)
        return False


def ensure_linkedin_session() -> Tuple[BrowserContext, Browser]:
    """Create or reuse a LinkedIn Playwright session in a browser context."""
    SESSION_PATH.parent.mkdir(parents=True, exist_ok=True)
    playwright = sync_playwright().start()
    browser = playwright.chromium.launch(headless=False)

    if SESSION_PATH.exists():
        age_seconds = time.time() - SESSION_PATH.stat().st_mtime
        context = browser.new_context(storage_state=str(SESSION_PATH))
        page = context.new_page()
        if age_seconds < 7 * 24 * 60 * 60 and _is_linkedin_authenticated(page):
            logger.info("Reusing existing LinkedIn session state from %s", SESSION_PATH)
            return context, browser

    logger.info("No valid LinkedIn session state found; starting manual login")
    print(
        "Please log in to LinkedIn manually, complete any 2FA/CAPTCHA, and then wait for the page to load. "
        f"The script will continue for up to {LOGIN_TIMEOUT_SECONDS} seconds."
    )

    context = browser.new_context()
    page = context.new_page()
    page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded", timeout=60000)

    # LinkedIn automation must comply with LinkedIn's User Agreement and the script pauses
    # for manual human login rather than automating credentials entry.
    deadline = time.time() + LOGIN_TIMEOUT_SECONDS
    last_url = ""
    while time.time() < deadline:
        current_url = page.url.lower()
        if current_url != last_url:
            logger.info("LinkedIn page updated to %s", current_url)
            last_url = current_url

        if _is_linkedin_authenticated(page):
            logger.info("LinkedIn login confirmed")
            context.storage_state(path=str(SESSION_PATH))
            return context, browser

        if "/login" in current_url:
            time.sleep(2)
        time.sleep(2)

    logger.warning("LinkedIn login confirmation timed out; proceeding with the existing context")
    context.storage_state(path=str(SESSION_PATH))
    return context, browser
