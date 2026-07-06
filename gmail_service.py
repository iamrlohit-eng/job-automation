from __future__ import annotations

import base64
import logging
from email.message import EmailMessage
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import CREDENTIALS_PATH, RECIPIENTS_PATH, RESUME_PATH, TOKEN_PATH
from utils import build_application_email_body, load_recipients

logger = logging.getLogger("job_automation.gmail")

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


def _get_gmail_service() -> Any:
    """Authenticate with the Gmail API and return a service object."""
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
        if creds and creds.valid:
            return build("gmail", "v1", credentials=creds)
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
            return build("gmail", "v1", credentials=creds)

    if not CREDENTIALS_PATH.exists():
        raise FileNotFoundError(
            "Missing Gmail OAuth client credentials. Place credentials/credentials.json before running."
        )

    flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
    creds = flow.run_local_server(port=0)
    TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    return build("gmail", "v1", credentials=creds)


def _build_message(recipient_name: str, recipient_email: str, sample_titles: list[str], company: str = "") -> EmailMessage:
    """Create a MIME multipart email with a resume attachment."""
    message = EmailMessage()
    message["To"] = recipient_email
    message["Subject"] = "Application Inquiry and Resume Submission"
    message.set_content(build_application_email_body(recipient_name, sample_titles, company))

    if RESUME_PATH.exists():
        with RESUME_PATH.open("rb") as handle:
            resume_data = handle.read()
        message.add_attachment(
            resume_data,
            maintype="application",
            subtype="pdf",
            filename=RESUME_PATH.name,
        )
    else:
        logger.warning("Resume file not found at %s; sending email without attachment", RESUME_PATH)

    return message


def send_application_emails(jobs: list[dict[str, str]]) -> None:
    """Send templated application emails to discovered recruiter contacts using the Gmail API."""
    recipients = load_recipients(RECIPIENTS_PATH)
    if not recipients:
        logger.warning("No recipients found in %s; skipping email send", RECIPIENTS_PATH)
        return

    service = _get_gmail_service()

    for job in jobs:
        recipient_email = job.get("recruiter_email") or recipients[0].get("email", "")
        recipient_name = recipients[0].get("name", "Recruiter")
        sample_titles = [job.get("title", "")]
        company = job.get("company", "")
        message = _build_message(recipient_name, recipient_email, sample_titles, company)
        encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")
        body = {"raw": encoded_message}
        try:
            sent_message = service.users().messages().send(userId="me", body=body).execute()
            logger.info("Email sent to %s for %s with Gmail message ID %s", recipient_email, job.get("title"), sent_message.get("id"))
        except HttpError as exc:
            logger.exception("Gmail API send failed for %s: %s", recipient_email, exc)
