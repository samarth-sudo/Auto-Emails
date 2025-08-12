"""Core functionality for Gmail Agent."""

import base64
import mimetypes
import os
import sys
from datetime import datetime
from typing import Dict, List, Optional, Any

import pandas as pd
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.date import DateTrigger
from dateutil import tz
from email.message import EmailMessage
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from .timeutils import parse_when
from .logging_utils import log_success, log_error, log_warning, log_scheduled, log_dry_run

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


def get_service():
    """Get Gmail API service with OAuth authentication."""
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists("credentials.json"):
                print("❌ credentials.json not found!")
                print("\nTo set up Gmail API access:")
                print("1. Go to https://console.cloud.google.com/")
                print("2. Create a new project or select existing")
                print("3. Enable Gmail API")
                print("4. Create OAuth 2.0 Client ID (Desktop app)")
                print("5. Download as 'credentials.json' and place in this directory")
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())
    return build("gmail", "v1", credentials=creds)


def build_message(sender: str, to: str, subject: str, body: str, 
                 cc: Optional[str] = None, bcc: Optional[str] = None, 
                 attachments: Optional[List[str]] = None, is_html: bool = False) -> Dict[str, str]:
    """Build email message.
    
    Args:
        sender: Sender email address
        to: Recipient email address
        subject: Email subject
        body: Email body content
        cc: CC recipients (comma-separated)
        bcc: BCC recipients (comma-separated)
        attachments: List of file paths to attach
        is_html: Whether body is HTML content
    
    Returns:
        Dictionary with 'raw' key containing base64-encoded message
    """
    msg = EmailMessage()
    msg["To"] = to
    msg["From"] = sender
    msg["Subject"] = subject
    if cc:
        msg["Cc"] = cc
    if bcc:
        msg["Bcc"] = bcc

    if is_html:
        msg.set_content(body, subtype='html')
    else:
        msg.set_content(body)

    # Attach files
    if attachments:
        for path in attachments:
            path = path.strip()
            if not path or path == "-":
                continue
            if not os.path.exists(path):
                print(f"[WARN] Attachment not found: {path}")
                continue
            ctype, encoding = mimetypes.guess_type(path)
            if ctype is None or encoding is not None:
                ctype = "application/octet-stream"
            maintype, subtype = ctype.split("/", 1)
            with open(path, "rb") as f:
                file_data = f.read()
            filename = os.path.basename(path)
            msg.add_attachment(file_data, maintype=maintype, subtype=subtype, filename=filename)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    return {"raw": raw}


def send_email(service, user_id: str, msg_body: Dict[str, str]) -> Optional[Dict[str, Any]]:
    """Send email via Gmail API.
    
    Args:
        service: Gmail API service instance
        user_id: Gmail user ID (usually 'me')
        msg_body: Message body dictionary with 'raw' key
    
    Returns:
        API response dictionary or None if failed
    """
    try:
        result = service.users().messages().send(userId=user_id, body=msg_body).execute()
        return result
    except Exception as e:
        print(f"[ERR] Failed to send email: {e}")
        return None


def render_template(text: str, row: Dict[str, str]) -> str:
    """Replace {column} placeholders with row data.
    
    Args:
        text: Template text with placeholders
        row: Dictionary of column values
    
    Returns:
        Rendered text with placeholders replaced
    """
    try:
        return text.format(**row)
    except KeyError as e:
        print(f"[WARN] Missing template key {e} in row data")
        return text


def load_csv(path: str) -> List[Dict[str, str]]:
    """Load and parse CSV file.
    
    Args:
        path: Path to CSV file
    
    Returns:
        List of dictionaries representing CSV rows
    """
    try:
        df = pd.read_csv(path).fillna("")
        return [{k: str(v) for k, v in row.items()} for _, row in df.iterrows()]
    except Exception as e:
        raise ValueError(f"Failed to read CSV file: {e}")


def estimate_size_mb(attachments: List[str]) -> float:
    """Estimate total size of attachments in MB.
    
    Args:
        attachments: List of file paths
    
    Returns:
        Estimated size in MB
    """
    total_size = 0
    for path in attachments:
        if os.path.exists(path):
            total_size += os.path.getsize(path)
    return total_size / (1024 * 1024)  # Convert to MB


def whoami(service) -> str:
    """Get email of authenticated user.
    
    Args:
        service: Gmail API service instance
    
    Returns:
        Email address of authenticated user or "me" if unable to determine
    """
    try:
        # Try to get profile information
        profile = service.users().getProfile(userId='me').execute()
        return profile.get('emailAddress', 'me')
    except Exception:
        return "me"


def send_immediately(rows: List[Dict[str, str]], tzinfo, 
                    dry_run: bool = False, logger=None, max_size_mb: Optional[int] = None) -> None:
    """Send emails immediately.
    
    Args:
        rows: List of email data dictionaries
        tzinfo: Timezone info
        dry_run: If True, only print what would be sent
        logger: Logger instance
        max_size_mb: Maximum attachment size warning threshold
    """
    service = get_service()
    
    for idx, row in enumerate(rows):
        to = row.get("email", "").strip()
        if not to:
            if logger:
                log_warning(logger, f"Row {idx + 1}: missing email")
            continue

        subject = render_template(row.get("subject", ""), row)
        body = render_template(row.get("body", ""), row)
        cc = row.get("cc", "").strip() or None
        bcc = row.get("bcc", "").strip() or None

        attachments_raw = row.get("attachments", "").strip()
        attachments = [p.strip() for p in attachments_raw.split(";") if p.strip()] if attachments_raw else []

        # Check attachment size
        if max_size_mb and attachments:
            size_mb = estimate_size_mb(attachments)
            if size_mb > max_size_mb:
                if logger:
                    log_warning(logger, f"Row {idx + 1}: attachments likely exceed {max_size_mb}MB (estimated {size_mb:.1f}MB)")

        if dry_run:
            if logger:
                log_dry_run(logger, f"Would send to {to} | Subject: {subject}")
                if attachments:
                    log_dry_run(logger, f"  Attachments: {attachments}")
        else:
            try:
                msg = build_message("me", to, subject, body, cc, bcc, attachments)
                res = send_email(service, "me", msg)
                if res:
                    if logger:
                        log_success(logger, f"Sent to {to} at {datetime.now(tzinfo).strftime('%Y-%m-%d %H:%M')} — id: {res.get('id')}")
                else:
                    if logger:
                        log_error(logger, f"Failed sending to {to}")
            except Exception as e:
                if logger:
                    log_error(logger, f"Failed sending to {to}: {e}")


def schedule_rows(rows: List[Dict[str, str]], tzinfo, 
                 dry_run: bool = False, logger=None, max_size_mb: Optional[int] = None) -> None:
    """Schedule emails for later sending.
    
    Args:
        rows: List of email data dictionaries
        tzinfo: Timezone info
        dry_run: If True, only print what would be scheduled
        logger: Logger instance
        max_size_mb: Maximum attachment size warning threshold
    """
    service = get_service()
    sched = BlockingScheduler(timezone=tzinfo)

    for idx, row in enumerate(rows):
        to = row.get("email", "").strip()
        if not to:
            if logger:
                log_warning(logger, f"Row {idx + 1}: missing email")
            continue

        subject = render_template(row.get("subject", ""), row)
        body = render_template(row.get("body", ""), row)
        cc = row.get("cc", "").strip() or None
        bcc = row.get("bcc", "").strip() or None

        attachments_raw = row.get("attachments", "").strip()
        attachments = [p.strip() for p in attachments_raw.split(";") if p.strip()] if attachments_raw else []

        send_at_str = row.get("send_at", "").strip()
        if not send_at_str:
            if logger:
                log_warning(logger, f"Row {idx + 1}: missing send_at")
            continue

        try:
            run_dt = parse_when(send_at_str, tzinfo)
        except ValueError as e:
            if logger:
                log_error(logger, f"Row {idx + 1}: {e}")
            continue

        # Check attachment size
        if max_size_mb and attachments:
            size_mb = estimate_size_mb(attachments)
            if size_mb > max_size_mb:
                if logger:
                    log_warning(logger, f"Row {idx + 1}: attachments likely exceed {max_size_mb}MB (estimated {size_mb:.1f}MB)")

        if dry_run:
            if logger:
                log_dry_run(logger, f"Would schedule email to {to} at {run_dt.strftime('%Y-%m-%d %H:%M %Z')}")
        else:
            if run_dt > datetime.now(tzinfo):
                def job(row=row, to=to, subject=subject, body=body, cc=cc, bcc=bcc, attachments=attachments):
                    try:
                        msg = build_message("me", to, subject, body, cc, bcc, attachments)
                        res = send_email(get_service(), "me", msg)
                        if res:
                            if logger:
                                log_success(logger, f"Sent to {to} at {datetime.now(tzinfo).strftime('%Y-%m-%d %H:%M')} — id: {res.get('id')}")
                        else:
                            if logger:
                                log_error(logger, f"Failed sending to {to}")
                    except Exception as e:
                        if logger:
                            log_error(logger, f"Failed sending to {to}: {e}")

                sched.add_job(job, trigger=DateTrigger(run_date=run_dt))
                if logger:
                    log_scheduled(logger, f"{to} at {run_dt.strftime('%Y-%m-%d %H:%M %Z')} | Subject: {subject}")
            else:
                if logger:
                    log_warning(logger, f"Skipping {to} - send time {run_dt.strftime('%Y-%m-%d %H:%M %Z')} is in the past")

    if not dry_run and sched.get_jobs():
        if logger:
            logger.info("Starting scheduler... Press Ctrl+C to exit")
        try:
            sched.start()
        except (KeyboardInterrupt, SystemExit):
            if logger:
                logger.info("Scheduler stopped by user")
            sched.shutdown()
