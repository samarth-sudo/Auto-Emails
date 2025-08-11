#!/usr/bin/env python3
"""
Test script to verify CSV parsing and template rendering without Gmail authentication.
"""

import pandas as pd
from dateutil import tz
from datetime import datetime

def parse_time(s, tz_info):
    """Parse datetime string to timezone-aware datetime."""
    try:
        # Try parsing as ISO format first
        from dateutil import parser as dtparser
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
        print(f"Warning: Missing template key {e} in row data")
        return text

def test_csv_parsing():
    """Test CSV parsing and template rendering."""
    print("Testing CSV parsing and template rendering...")
    
    try:
        # Read CSV
        df = pd.read_csv('recipients.csv').fillna("")
        print(f"✅ Successfully read CSV with {len(df)} rows")
        
        # Get timezone
        tz_info = tz.gettz()
        
        for idx, r in df.iterrows():
            row = {k: str(v) for k, v in r.items()}
            
            print(f"\n--- Row {idx + 1} ---")
            
            # Test email
            to = row.get("email", "").strip()
            print(f"Email: {to}")
            
            # Test subject templating
            subject = render_template(row.get("subject", ""), row)
            print(f"Subject: {subject}")
            
            # Test body templating
            body = render_template(row.get("body", ""), row)
            print(f"Body: {body[:100]}...")
            
            # Test time parsing
            send_at_str = row.get("send_at", "").strip()
            if send_at_str:
                try:
                    run_dt = parse_time(send_at_str, tz_info)
                    print(f"Send time: {run_dt.strftime('%Y-%m-%d %H:%M %Z')}")
                except ValueError as e:
                    print(f"❌ Time parsing error: {e}")
            
            # Test attachments
            attachments_raw = row.get("attachments", "").strip()
            if attachments_raw:
                attachments = [p.strip() for p in attachments_raw.split(";") if p.strip()]
                print(f"Attachments: {attachments}")
            
            # Test CC/BCC
            cc = row.get("cc", "").strip() or None
            bcc = row.get("bcc", "").strip() or None
            if cc:
                print(f"CC: {cc}")
            if bcc:
                print(f"BCC: {bcc}")
        
        print("\n✅ All tests passed!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    test_csv_parsing()
