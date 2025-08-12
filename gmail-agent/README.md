# Gmail Agent

A command-line tool for scheduling and sending emails via the Gmail API with support for attachments, templating, and timezone-aware scheduling.

## Features

- 📧 **Gmail API Integration**: Uses OAuth 2.0 for secure authentication
- ⏰ **Scheduled Sending**: Schedule emails for specific dates and times
- 📎 **Multiple Attachments**: Support for multiple files per email
- 📝 **Template Support**: Use `{column_name}` placeholders in subject/body
- 📊 **CSV Input**: Read recipient data from CSV files
- 🕐 **Timezone Support**: Auto-detect local timezone with override options
- 📋 **CC/BCC Support**: Include additional recipients
- 🔍 **Dry Run Mode**: Preview what would be sent without actually sending
- 📝 **Comprehensive Logging**: Human-readable logs with optional file output

## Installation

### Development Installation

```bash
git clone <repository-url>
cd gmail-agent
pip install -e .
```

### Production Installation

```bash
pip install gmail-agent
```

## Google API Setup

### Step 1: Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Note your project ID

### Step 2: Enable Gmail API

1. In your project, go to **APIs & Services** > **Library**
2. Search for "Gmail API"
3. Click on "Gmail API" and press **Enable**

### Step 3: Create OAuth 2.0 Credentials

1. Go to **APIs & Services** > **Credentials**
2. Click **Create Credentials** > **OAuth client ID**
3. If prompted, configure the OAuth consent screen:
   - User Type: External
   - App name: "Gmail Agent"
   - User support email: Your email
   - Developer contact information: Your email
4. For OAuth client ID:
   - Application type: **Desktop app**
   - Name: "Gmail Agent Desktop"
5. Click **Create**
6. Download the JSON file and rename it to `credentials.json`
7. Place `credentials.json` in your working directory

## Usage

### Basic Commands

```bash
# Check version
gmail-agent --version

# Check authentication status
gmail-agent creds

# Send a test email
gmail-agent test you@example.com

# Send emails immediately
gmail-agent send examples/recipients.csv

# Schedule emails for later
gmail-agent schedule examples/recipients.csv
```

### Command Options

#### Global Options
- `--version`: Show version and exit
- `--log-file <path>`: Write logs to file in addition to console

#### Schedule Command
```bash
gmail-agent schedule <csv> [OPTIONS]

Options:
  --tz TIMEZONE        Timezone override (e.g., America/Chicago)
  --dry-run           Print what would be scheduled without actually scheduling
  --log-file PATH     Log file path
  --max-size-mb INT   Warn if attachments likely exceed this size in MB
```

#### Send Command
```bash
gmail-agent send <csv> [OPTIONS]

Options:
  --tz TIMEZONE        Timezone override (e.g., America/Chicago)
  --dry-run           Print what would be sent without actually sending
  --log-file PATH     Log file path
  --max-size-mb INT   Warn if attachments likely exceed this size in MB
```

#### Test Command
```bash
gmail-agent test <email> [OPTIONS]

Options:
  --log-file PATH     Log file path
```

#### Creds Command
```bash
gmail-agent creds [OPTIONS]

Options:
  --log-file PATH     Log file path
```

### Examples

**Dry run (preview only)**:
```bash
gmail-agent send examples/recipients.csv --dry-run
```

**Schedule with custom timezone**:
```bash
gmail-agent schedule examples/recipients.csv --tz America/Chicago
```

**Send with logging**:
```bash
gmail-agent send examples/recipients.csv --log-file email_agent.log
```

**Check attachment size**:
```bash
gmail-agent send examples/recipients.csv --max-size-mb 20
```

## CSV Format

The CSV file must contain these required columns:

| Column | Required | Description |
|--------|----------|-------------|
| `email` | Yes | Recipient email address |
| `subject` | Yes | Email subject (supports templating) |
| `body` | Yes | Email body (supports templating) |
| `send_at` | Yes* | Send time (YYYY-MM-DD HH:MM or ISO format) |

*Required for `schedule` command, optional for `send` command

Optional columns:

| Column | Description |
|--------|-------------|
| `attachments` | File paths separated by semicolons (;) |
| `cc` | CC recipients (comma-separated) |
| `bcc` | BCC recipients (comma-separated) |
| `name` | Recipient name (for templating) |
| `company` | Company name (for templating) |
| Any other column | Available for templating |

### CSV Example

```csv
email,subject,body,send_at,attachments,cc,bcc,name,company
alex@example.com,"Welcome to {company}!","Hi {name}, welcome aboard!","2025-08-12 10:15","","","","Alex","Acme Inc"
maria@example.com,"Your contract","Hi {name}, please find attached.","2025-08-12 18:30","docs/Contract.pdf;docs/NDA.pdf","ops@example.com","legal@example.com","Maria","Globex"
```

## Templating

Use `{column_name}` placeholders in subject and body fields. Any CSV column can be referenced:

- `{name}` - Replaced with the name column value
- `{company}` - Replaced with the company column value
- `{email}` - Replaced with the email address

**Example**:
```
Subject: Welcome to {company}, {name}!
Body: Hi {name}, Welcome to {company}! Your email is {email}.
```

## Timezone Behavior

- **Default**: Auto-detects your machine's local timezone
- **Environment variable**: Set `EMAIL_AGENT_TZ=America/Chicago`
- **Command line**: Use `--tz America/Chicago`

Common timezone examples:
- `America/New_York`
- `America/Chicago`
- `America/Denver`
- `America/Los_Angeles`
- `Europe/London`
- `Asia/Tokyo`

## First Run

On first run, the tool will:

1. Check for `credentials.json`
2. Open your browser for OAuth authentication
3. Ask you to authorize the application
4. Save authentication token to `token.json`
5. Begin processing your CSV file

## Attachment Guidelines

- **Multiple files**: Separate paths with semicolons (`;`)
- **File size**: Total email size limited to 25MB (Gmail limit)
- **Missing files**: Tool warns but continues sending
- **Supported formats**: All file types supported
- **Size warnings**: Use `--max-size-mb` to get warnings for large attachments

**Example**:
```
attachments
report.pdf;agenda.docx;image.jpg
```

## Logging

The tool provides detailed logging:

- **Console output**: Human-readable status messages
- **File logging**: Optional `--log-file` parameter
- **Log levels**: INFO, WARNING, ERROR
- **Message prefixes**: [OK], [ERR], [SCHEDULED], [WARN], [DRY-RUN]

**Example output**:
```
2025-08-11 18:14:25 - INFO - [SCHEDULED] alex@example.com at 2025-08-12 10:15:00 CDT | Subject: Welcome to Acme Inc!
2025-08-12 10:15:01 - INFO - [OK] Sent to alex@example.com at 2025-08-12 10:15:01 — id: 18b1234567890abc
```

## Troubleshooting

### Common Issues

**"credentials.json not found"**
- Download OAuth credentials from Google Cloud Console
- Rename to `credentials.json`
- Place in your working directory

**"Authentication failed"**
- Delete `token.json` and re-authenticate
- Check that Gmail API is enabled in your project

**"Invalid datetime format"**
- Use `YYYY-MM-DD HH:MM` format
- Or ISO 8601 format
- Check timezone settings

**"Attachment not found"**
- Verify file paths are correct
- Use absolute paths if needed
- Check file permissions

### Getting Help

- Check the logs for detailed error messages
- Verify your CSV format matches the requirements
- Ensure all required columns are present
- Test with `--dry-run` first

## Security Notes

- `credentials.json` contains sensitive OAuth data
- `token.json` contains your authentication tokens
- Never commit these files to version control
- Use `.gitignore` to exclude them

## File Structure

```
gmail-agent/
├── src/
│   └── gmail_agent/
│       ├── __init__.py
│       ├── cli.py          # Command-line interface
│       ├── core.py         # Core functionality
│       ├── timeutils.py    # Timezone and datetime utilities
│       └── logging_utils.py # Logging utilities
├── examples/
│   └── recipients.csv      # Example CSV file
├── pyproject.toml          # Package configuration
├── README.md              # This file
├── .gitignore             # Git ignore file
├── credentials.json       # OAuth credentials (you provide)
└── token.json             # Authentication token (auto-generated)
```

## License

This project is open source and available under the MIT License.
