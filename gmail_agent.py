#!/usr/bin/env python3
"""
Gmail Scheduling Agent
Sends individual emails via Gmail API with per-recipient scheduled times.
"""

import argparse
import base64
import logging
import mimetypes
import os
import sys
from datetime import datetime
from email.message import EmailMessage

import pandas as pd
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.date import DateTrigger
from dateutil import parser as dtparser
from dateutil import tz
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

def setup_logging(log_file=None):
    """Setup logging configuration."""
    level = logging.INFO
    format_str = '%(asctime)s - %(levelname)s - %(message)s'
    
    if log_file:
        logging.basicConfig(
            level=level,
            format=format_str,
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
    else:
        logging.basicConfig(level=level, format=format_str)

def get_timezone(tz_override=None):
    """Get timezone for date parsing."""
    if tz_override:
        return tz.gettz(tz_override)
    elif os.getenv('EMAIL_AGENT_TZ'):
        return tz.gettz(os.getenv('EMAIL_AGENT_TZ'))
    else:
        return tz.gettz()  # auto-detect local timezone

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

def build_message(sender, to, subject, body, cc=None, bcc=None, attachments=None):
    """Build email message."""
    msg = EmailMessage()
    msg["To"] = to
    msg["From"] = sender
    msg["Subject"] = subject
    if cc:
        msg["Cc"] = cc
    if bcc:
        msg["Bcc"] = bcc

    msg.set_content(body)

    # Attach files
    if attachments:
        for path in attachments:
            path = path.strip()
            if not path or path == "-":
                continue
            if not os.path.exists(path):
                logging.warning(f"Attachment not found: {path}")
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

def send_email(service, user_id, msg_body):
    """Send email via Gmail API."""
    try:
        result = service.users().messages().send(userId=user_id, body=msg_body).execute()
        return result
    except Exception as e:
        logging.error(f"Failed to send email: {e}")
        return None

def parse_time(s, tz_info):
    """Parse datetime string to timezone-aware datetime."""
    try:
        # Try parsing as ISO format first
        dt = dtparser.parse(s)
    except ValueError:
        # Try parsing as YYYY-MM-DD HH:MM format
        try:
            dt = datetime.strptime(s, '%Y-%m-%d %H:%M')
        except ValueError:
            raise ValueError(f"Invalid datetime format: {s}. Use YYYY-MM-DD HH:MM or ISO format")
    
    # If naive datetime, assume local timezone
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=tz_info)
    
    return dt.astimezone(tz_info)

def render_template(text, row):
    """Replace {column} placeholders with row data."""
    try:
        return text.format(**row)
    except KeyError as e:
        logging.warning(f"Missing template key {e} in row data")
        return text

def schedule_from_csv(csv_path, sender="me", tz_info=None, dry_run=False, send_now=False):
    """Read CSV and schedule/send emails."""
    try:
        df = pd.read_csv(csv_path).fillna("")
    except Exception as e:
        logging.error(f"Failed to read CSV file: {e}")
        return
    
    # Validate required columns
    required_columns = ['email', 'subject', 'body', 'send_at']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        logging.error(f"Missing required columns: {missing_columns}")
        return
    
    service = get_service()
    sched = BlockingScheduler(timezone=tz_info)

    for idx, r in df.iterrows():
        row = {k: str(v) for k, v in r.items()}

        to = row.get("email", "").strip()
        if not to:
            logging.warning(f"Row {idx}: missing email")
            continue

        subject = render_template(row.get("subject", ""), row)
        body = render_template(row.get("body", ""), row)
        cc = row.get("cc", "").strip() or None
        bcc = row.get("bcc", "").strip() or None

        attachments_raw = row.get("attachments", "").strip()
        attachments = [p.strip() for p in attachments_raw.split(";") if p.strip()] if attachments_raw else []

        send_at_str = row.get("send_at", "").strip()
        if not send_at_str:
            logging.warning(f"Row {idx}: missing send_at")
            continue

        try:
            run_dt = parse_time(send_at_str, tz_info)
        except ValueError as e:
            logging.error(f"Row {idx}: {e}")
            continue

        if send_now:
            # Send immediately
            try:
                msg = build_message(sender, to, subject, body, cc, bcc, attachments)
                res = send_email(service, sender, msg)
                if res:
                    logging.info(f"[OK] Sent to {to} at {datetime.now(tz_info).strftime('%Y-%m-%d %H:%M')} — id: {res.get('id')}")
                else:
                    logging.error(f"[ERR] Failed sending to {to}")
            except Exception as e:
                logging.error(f"[ERR] Failed sending to {to}: {e}")
        elif dry_run:
            # Just print what would be scheduled
            logging.info(f"[DRY-RUN] Would schedule email to {to} at {run_dt.strftime('%Y-%m-%d %H:%M %Z')}")
        else:
            # Schedule for later
            if run_dt > datetime.now(tz_info):
                def job(row=row, to=to, subject=subject, body=body, cc=cc, bcc=bcc, attachments=attachments):
                    try:
                        msg = build_message(sender, to, subject, body, cc, bcc, attachments)
                        res = send_email(get_service(), sender, msg)
                        if res:
                            logging.info(f"[OK] Sent to {to} at {datetime.now(tz_info).strftime('%Y-%m-%d %H:%M')} — id: {res.get('id')}")
                        else:
                            logging.error(f"[ERR] Failed sending to {to}")
                    except Exception as e:
                        logging.error(f"[ERR] Failed sending to {to}: {e}")

                sched.add_job(job, trigger=DateTrigger(run_date=run_dt))
                logging.info(f"[SCHEDULED] {to} at {run_dt.strftime('%Y-%m-%d %H:%M %Z')} | Subject: {subject}")
            else:
                logging.warning(f"Skipping {to} - send time {run_dt.strftime('%Y-%m-%d %H:%M %Z')} is in the past")

    if not dry_run and not send_now and sched.get_jobs():
        logging.info("Starting scheduler... Press Ctrl+C to exit")
        try:
            sched.start()
        except (KeyboardInterrupt, SystemExit):
            logging.info("Scheduler stopped by user")
            sched.shutdown()

def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Gmail Scheduling Agent')
    parser.add_argument('csv_file', help='Path to recipients CSV file')
    parser.add_argument('--tz', help='Timezone override (e.g., America/Chicago)')
    parser.add_argument('--dry-run', action='store_true', help='Print what would be sent without actually sending')
    parser.add_argument('--now', action='store_true', help='Send immediately, ignore schedules')
    parser.add_argument('--log-file', help='Log file path')
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.log_file)
    
    # Get timezone
    tz_info = get_timezone(args.tz)
    
    # Validate CSV file exists
    if not os.path.exists(args.csv_file):
        logging.error(f"CSV file not found: {args.csv_file}")
        sys.exit(1)
    
    # Process CSV
    schedule_from_csv(args.csv_file, sender="me", tz_info=tz_info, dry_run=args.dry_run, send_now=args.now)

if __name__ == "__main__":
    main()
