# Gmail Scheduling Agent

A Python CLI tool that sends individual emails via the Gmail API with per-recipient scheduled times, attachments, and lightweight templating.

## Features

- 📧 **Gmail API Integration**: Uses OAuth 2.0 for secure authentication
- ⏰ **Per-Recipient Scheduling**: Each email can have its own send time
- 📎 **Multiple Attachments**: Support for multiple files per email
- 📝 **Template Support**: Use `{column_name}` placeholders in subject/body
- 📊 **CSV Input**: Read recipient data from CSV files
- 🕐 **Timezone Support**: Auto-detect local timezone with override options
- 📋 **CC/BCC Support**: Include additional recipients
- 🔍 **Dry Run Mode**: Preview what would be sent without actually sending
- 📝 **Comprehensive Logging**: Human-readable logs with optional file output

## Prerequisites

- Python 3.9 or higher
- Gmail account with API access
- Google Cloud project with Gmail API enabled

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
   - App name: "Gmail Scheduling Agent"
   - User support email: Your email
   - Developer contact information: Your email
4. For OAuth client ID:
   - Application type: **Desktop app**
   - Name: "Gmail Agent Desktop"
5. Click **Create**
6. Download the JSON file and rename it to `credentials.json`
7. Place `credentials.json` in the same directory as `gmail_agent.py`

## Installation

1. **Clone or download the files** to your local machine

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Place your `credentials.json`** in the project directory

## Usage

### Basic Usage

```bash
python gmail_agent.py recipients.csv
```

### Command Line Options

```bash
python gmail_agent.py recipients.csv [OPTIONS]

Options:
  --tz TIMEZONE        Timezone override (e.g., America/Chicago)
  --dry-run           Print what would be sent without actually sending
  --now               Send immediately, ignore schedules
  --log-file PATH     Log file path
  -h, --help          Show help message
```

### Examples

**Dry run (preview only)**:
```bash
python gmail_agent.py recipients.csv --dry-run
```

**Send immediately**:
```bash
python gmail_agent.py recipients.csv --now
```

**Custom timezone**:
```bash
python gmail_agent.py recipients.csv --tz America/Chicago
```

**With logging**:
```bash
python gmail_agent.py recipients.csv --log-file email_agent.log
```

## CSV Format

The CSV file must contain these required columns:

| Column | Required | Description |
|--------|----------|-------------|
| `email` | Yes | Recipient email address |
| `subject` | Yes | Email subject (supports templating) |
| `body` | Yes | Email body (supports templating) |
| `send_at` | Yes | Send time (YYYY-MM-DD HH:MM or ISO format) |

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
john@example.com,Meeting for {name},Hi {name},2024-01-15 09:00,report.pdf,jane@example.com,,John,Acme Corp
sarah@example.com,Welcome to {company}!,Dear {name},2024-01-15 14:30,welcome.pdf,hr@example.com,,Sarah,Tech Inc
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

On first run, the script will:

1. Check for `credentials.json`
2. Open your browser for OAuth authentication
3. Ask you to authorize the application
4. Save authentication token to `token.json`
5. Begin processing your CSV file

## Attachment Guidelines

- **Multiple files**: Separate paths with semicolons (`;`)
- **File size**: Total email size limited to 25MB
- **Missing files**: Script warns but continues sending
- **Supported formats**: All file types supported

**Example**:
```
attachments
report.pdf;agenda.docx;image.jpg
```

## Logging

The script provides detailed logging:

- **Console output**: Human-readable status messages
- **File logging**: Optional `--log-file` parameter
- **Log levels**: INFO, WARNING, ERROR

**Example output**:
```
2024-01-15 08:55:00 - INFO - [SCHEDULED] Email to john@example.com at 2024-01-15 09:00:00
2024-01-15 09:00:00 - INFO - [OK] Sent to john@example.com at 2024-01-15 09:00:01 — id:18b1234567890abc
```

## Acceptance Tests

### 1. Dry Run Test

```bash
python gmail_agent.py recipients.csv --dry-run
```

**Expected**: Schedules printed, no OAuth prompt after first run.

### 2. Immediate Send Test

```bash
python gmail_agent.py recipients.csv --now
```

**Expected**: Actual sends; IDs logged.

### 3. Scheduled Test

1. Set one row 2 minutes in the future
2. Run: `python gmail_agent.py recipients.csv`
3. Wait for the scheduled time
4. Verify email fires on time

### 4. Missing Attachment Test

1. Add a non-existent file path to attachments column
2. Run the script
3. **Expected**: Warning but email still sends

## Troubleshooting

### Common Issues

**"credentials.json not found"**
- Download OAuth credentials from Google Cloud Console
- Rename to `credentials.json`
- Place in project directory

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
├── gmail_agent.py      # Main script
├── recipients.csv      # Sample CSV file
├── requirements.txt    # Python dependencies
├── README.md          # This file
├── .gitignore         # Git ignore file
├── credentials.json   # OAuth credentials (you provide)
└── token.json         # Authentication token (auto-generated)
```

## License

This project is open source and available under the MIT License.
