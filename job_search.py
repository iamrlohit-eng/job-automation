from __future__ import annotations

import logging
import random
import re
import time
from typing import Any

from playwright.sync_api import BrowserContext

from config import LOCATION_FILTER, SEARCH_KEYWORDS
from utils import append_jobs_csv

logger = logging.getLogger("job_automation.job_search")


def extract_public_email_addresses(text: str) -> list[str]:
    """Extract visible email addresses from public page text using a simple regex."""
    return re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)


def _safe_text(locator: Any) -> str:
    """Return a visible text value if available; otherwise an empty string."""
    try:
        if locator.count() > 0:
            text = locator.first.inner_text().strip()
            if text:
                return text
    except Exception as exc:  # noqa: BLE001
        logger.debug("Unable to read text from locator: %s", exc)
    return ""


def _extract_job_card_data(card: Any, base_url: str) -> dict[str, str]:
    """Extract publicly visible job card information from a LinkedIn results card."""
    job_url = ""
    title = ""
    company = ""
    location = ""
    recruiter_email = ""

    try:
        visible_text = card.inner_text().strip()
        lines = [line.strip() for line in visible_text.splitlines() if line.strip()]
        if lines:
            title = lines[0]
        if len(lines) > 1:
            company = lines[1]
        if len(lines) > 2:
            location = lines[-1]
        if company and title and company == title:
            company = ""
        if not company and len(lines) > 2:
            company = lines[1]

        link = card.locator("a[href*='/jobs/view/']").first
        if link.count() > 0:
            href = link.get_attribute("href")
            if href:
                job_url = href if href.startswith("http") else f"{base_url}{href}" if href.startswith("/") else href
    except Exception as exc:  # noqa: BLE001
        logger.debug("A job card could not be parsed cleanly: %s", exc)

    return {
        "title": title,
        "company": company,
        "location": location,
        "url": job_url,
        "recruiter_email": recruiter_email,
    }


def enrich_job_with_recruiter_email(context: BrowserContext, job: dict[str, str]) -> dict[str, str]:
    """Open a public job page and extract recruiter email addresses if they are visible."""
    if not job.get("url"):
        return job

    try:
        page = context.new_page()
        page.goto(job["url"], wait_until="domcontentloaded", timeout=90000)
        time.sleep(random.uniform(2, 4))
        body_text = page.locator("body").inner_text()
        emails = extract_public_email_addresses(body_text)
        if emails:
            job["recruiter_email"] = emails[0]
        page.close()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Unable to enrich %s with recruiter email: %s", job.get("url"), exc)
    return job


def search_jobs(context: BrowserContext) -> list[dict[str, str]]:
    """Search LinkedIn Jobs for public results using the visible UI and save them to CSV."""
    keywords = "+".join(SEARCH_KEYWORDS.split())
    location = "+".join(LOCATION_FILTER.split())
    search_url = (
        f"https://www.linkedin.com/jobs/search/?keywords={keywords}&location={location}"
        f"&f_TPR=r86400"
    )

    page = context.new_page()
    page.goto(search_url, wait_until="domcontentloaded", timeout=90000)
    time.sleep(random.uniform(3, 6))

    jobs: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    scroll_attempts = 8

    for _ in range(scroll_attempts):
        try:
            cards = page.locator("li.jobs-search-results__list-item")
            for index in range(cards.count()):
                card = cards.nth(index)
                if not card.is_visible():
                    continue
                job_data = _extract_job_card_data(card, "https://www.linkedin.com")
                if job_data["url"] and job_data["url"] not in seen_urls:
                    seen_urls.add(job_data["url"])
                    jobs.append(job_data)

            job_links = page.locator("a[href*='/jobs/view/']")
            for index in range(job_links.count()):
                link = job_links.nth(index)
                if not link.is_visible():
                    continue
                href = link.get_attribute("href")
                if not href or href in seen_urls:
                    continue
                title = (link.inner_text() or "").strip()
                if not title:
                    continue
                seen_urls.add(href)
                jobs.append(
                    {
                        "title": title,
                        "company": "",
                        "location": "",
                        "url": href if href.startswith("http") else f"https://www.linkedin.com{href}",
                        "recruiter_email": "",
                    }
                )

            page.mouse.wheel(0, 2000)
            time.sleep(random.uniform(2, 5))
        except Exception as exc:  # noqa: BLE001
            logger.warning("A layout change interrupted job-card parsing: %s", exc)
            continue

    for index, job in enumerate(jobs):
        jobs[index] = enrich_job_with_recruiter_email(context, job)

    append_jobs_csv(jobs)
    return jobs
