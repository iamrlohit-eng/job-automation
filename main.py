from __future__ import annotations

import argparse
import logging
from pathlib import Path

from config import BASE_DIR, LOG_LEVEL
from gmail_service import send_application_emails
from job_search import search_jobs
from linkedin import ensure_linkedin_session
from utils import setup_logging


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments for the automation workflow."""
    parser = argparse.ArgumentParser(description="Automate a LinkedIn job application workflow")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Search for jobs and prepare emails without sending anything",
    )
    return parser.parse_args()


def main() -> None:
    """Run the end-to-end workflow for job discovery and optional email sending."""
    args = parse_args()
    setup_logging(BASE_DIR, LOG_LEVEL)
    logger = logging.getLogger("job_automation")

    logger.info("Starting job automation workflow")
    context, browser = ensure_linkedin_session()

    try:
        jobs = search_jobs(context)
        logger.info("Discovered %s visible jobs", len(jobs))

        if args.dry_run:
            logger.info("Dry run enabled; Gmail sending was skipped")
            return

        send_application_emails(jobs)
    finally:
        if browser is not None:
            browser.close()


if __name__ == "__main__":
    main()
