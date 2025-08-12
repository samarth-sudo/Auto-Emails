"""Command-line interface for Gmail Agent."""

import argparse
import sys
from typing import Optional

from . import __version__
from .core import get_service, whoami, load_csv, send_immediately, schedule_rows
from .timeutils import resolve_tz
from .logging_utils import make_logger


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Gmail Agent - Schedule and send emails via Gmail API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  gmail-agent send examples/recipients.csv --dry-run
  gmail-agent schedule examples/recipients.csv --tz America/Chicago
  gmail-agent test you@example.com
  gmail-agent creds
        """
    )
    
    # Global options
    parser.add_argument('--version', action='version', version=f'gmail-agent {__version__}')
    
    # Create subparsers
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Schedule command
    schedule_parser = subparsers.add_parser('schedule', help='Schedule emails for later sending')
    schedule_parser.add_argument('csv', help='Path to CSV file with email data')
    schedule_parser.add_argument('--tz', help='Timezone override (e.g., America/Chicago)')
    schedule_parser.add_argument('--dry-run', action='store_true', help='Print what would be scheduled without actually scheduling')
    schedule_parser.add_argument('--log-file', help='Log file path')
    schedule_parser.add_argument('--max-size-mb', type=int, help='Warn if attachments likely exceed this size in MB')
    
    # Send command
    send_parser = subparsers.add_parser('send', help='Send emails immediately')
    send_parser.add_argument('csv', help='Path to CSV file with email data')
    send_parser.add_argument('--tz', help='Timezone override (e.g., America/Chicago)')
    send_parser.add_argument('--dry-run', action='store_true', help='Print what would be sent without actually sending')
    send_parser.add_argument('--log-file', help='Log file path')
    send_parser.add_argument('--max-size-mb', type=int, help='Warn if attachments likely exceed this size in MB')
    
    # Test command
    test_parser = subparsers.add_parser('test', help='Send a test email')
    test_parser.add_argument('email', help='Email address to send test to')
    test_parser.add_argument('--log-file', help='Log file path')
    
    # Creds command
    creds_parser = subparsers.add_parser('creds', help='Show current authentication status')
    creds_parser.add_argument('--log-file', help='Log file path')
    
    args = parser.parse_args()
    
    # If no command specified, show help
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # Setup logging
    logger = make_logger(getattr(args, 'log_file', None))
    
    try:
        if args.command == 'schedule':
            handle_schedule(args, logger)
        elif args.command == 'send':
            handle_send(args, logger)
        elif args.command == 'test':
            handle_test(args, logger)
        elif args.command == 'creds':
            handle_creds(args, logger)
    except KeyboardInterrupt:
        logger.info("Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)


def handle_schedule(args, logger):
    """Handle schedule command."""
    # Resolve timezone
    tzinfo = resolve_tz(override=args.tz)
    
    # Load CSV
    try:
        rows = load_csv(args.csv)
        logger.info(f"Loaded {len(rows)} rows from {args.csv}")
    except Exception as e:
        logger.error(f"Failed to load CSV: {e}")
        sys.exit(1)
    
    # Schedule emails
    schedule_rows(rows, tzinfo, args.dry_run, logger, args.max_size_mb)


def handle_send(args, logger):
    """Handle send command."""
    # Resolve timezone
    tzinfo = resolve_tz(override=args.tz)
    
    # Load CSV
    try:
        rows = load_csv(args.csv)
        logger.info(f"Loaded {len(rows)} rows from {args.csv}")
    except Exception as e:
        logger.error(f"Failed to load CSV: {e}")
        sys.exit(1)
    
    # Send emails immediately
    send_immediately(rows, tzinfo, args.dry_run, logger, args.max_size_mb)


def handle_test(args, logger):
    """Handle test command."""
    try:
        service = get_service()
        user_email = whoami(service)
        
        # Send test email
        from .core import build_message, send_email
        
        test_msg = build_message(
            sender="me",
            to=args.email,
            subject="Gmail-Agent Test",
            body="This is a test email from Gmail-Agent. If you receive this, your setup is working correctly!"
        )
        
        result = send_email(service, "me", test_msg)
        if result:
            logger.info(f"Test email sent successfully to {args.email}")
            logger.info(f"Gmail message ID: {result.get('id')}")
            logger.info(f"Sent from: {user_email}")
        else:
            logger.error("Failed to send test email")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Test failed: {e}")
        sys.exit(1)


def handle_creds(args, logger):
    """Handle creds command."""
    try:
        service = get_service()
        user_email = whoami(service)
        
        logger.info(f"Authentication successful")
        logger.info(f"Active account: {user_email}")
        
        # Check if credentials.json exists
        import os
        if os.path.exists("credentials.json"):
            logger.info("credentials.json found")
        else:
            logger.warning("credentials.json not found")
        
        # Check if token.json exists
        if os.path.exists("token.json"):
            logger.info("token.json found (OAuth token saved)")
        else:
            logger.warning("token.json not found (will need OAuth flow on next use)")
            
    except Exception as e:
        logger.error(f"Credential check failed: {e}")
        sys.exit(1)
