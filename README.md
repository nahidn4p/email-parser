# Yahoo Email Fetcher

A lightweight Python script that connects to Yahoo Mail via IMAP and stores emails in a local SQLite database.

## Features

- Connects to Yahoo Mail using IMAP4_SSL (port 993)
- Fetches all emails from the INBOX
- Decodes MIME-encoded subjects and bodies (supports UTF-8 and other encodings)
- Extracts plain text email bodies
- Stores emails in a SQLite database with deduplication (using Message-ID)
- Handles multipart emails correctly
- Zero external dependencies (uses Python standard library only)

---

## Prerequisites

- Python 3.7+
- A Yahoo Mail account
- A Yahoo App Password (not your account password)

---

## Setup

### 1. Generate a Yahoo App Password

Yahoo requires an App Password for IMAP access (your main account password won't work):

1. Sign in to your Yahoo account at [https://login.yahoo.com](https://login.yahoo.com)
2. Navigate to **Account Security**
3. Scroll down to **App passwords**
4. Select "Mail" from the app dropdown
5. Click **Generate password**
6. Copy the 16-character password (format: `xxxx xxxx xxxx xxxx`)

### 2. Configure the Script

Open `fetch_yahoo.py` and update the configuration section at the top:

```python
EMAIL = "your_email@yahoo.com"
APP_PASSWORD = "your_yahoo_app_password"
```

You can also customize these optional settings:

```python
IMAP_SERVER = "imap.mail.yahoo.com"
IMAP_PORT = 993
DB_NAME = "emails.db"
```

### 3. Run the Script

No dependencies to install — Python's standard library handles everything:

```bash
python fetch_yahoo.py
```

---

## Usage

### First Run

On the first execution, the script will:

1. Create `emails.db` (SQLite database)
2. Create the `emails` table
3. Connect to Yahoo Mail
4. Fetch and save all emails from INBOX

### Subsequent Runs

Later runs will:

- Fetch any new emails in the INBOX
- Skip emails already saved (deduplication by Message-ID)
- Print confirmation for each saved email

### Output Example

```
Found 150 emails
Saved: Meeting Tomorrow
Saved: Your Order Confirmation
Saved: Newsletter - May Update
All emails saved successfully.
```

---

## Database Schema

The SQLite database uses a single table:

```sql
CREATE TABLE emails (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id TEXT UNIQUE,
    sender TEXT,
    subject TEXT,
    date TEXT,
    body TEXT
);
```

| Column     | Type    | Constraints | Description                          |
|------------|---------|-------------|--------------------------------------|
| `id`       | INTEGER | PK, AUTO    | Auto-incrementing primary key        |
| `message_id` | TEXT | UNIQUE     | Email's unique Message-ID header     |
| `sender`   | TEXT    | -           | Sender's email address               |
| `subject`  | TEXT    | -           | Decoded email subject                |
| `date`     | TEXT    | -           | Email Date header                   |
| `body`     | TEXT    | -           | Plain text body content             |

---

## Querying the Database

Use the SQLite CLI or any SQLite client:

```bash
sqlite3 emails.db
```

### Example Queries

```sql
-- View all emails (subject, sender, date)
SELECT subject, sender, date FROM emails;

-- Search emails by sender
SELECT * FROM emails WHERE sender LIKE '%@gmail.com%';

-- Search emails by subject keyword
SELECT * FROM emails WHERE subject LIKE '%invoice%';

-- View a specific email's content
SELECT subject, body FROM emails WHERE id = 5;

-- Count total emails saved
SELECT COUNT(*) FROM emails;

-- List unique senders
SELECT DISTINCT sender FROM emails;
```

---

## How It Works

### 1. Database Initialization

```python
def init_db():
    # Creates emails table if it doesn't exist
    # Uses IF NOT EXISTS to be idempotent
```

### 2. IMAP Connection

```python
mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
mail.login(EMAIL, APP_PASSWORD)
mail.select("INBOX")
```

- Uses SSL on port 993 (standard IMAPS)
- Logs in with app password credentials
- Selects the INBOX folder

### 3. Email Fetching

```python
status, messages = mail.search(None, "ALL")
email_ids = messages[0].split()
```

- Searches for all emails in INBOX
- Returns list of email IDs
- Each ID is fetched individually with `mail.fetch(email_id, "(RFC822)")`

### 4. MIME Decoding

```python
def decode_mime_words(s):
    # Handles encoded-word subjects like: =?UTF-8?B?aGVsbG8gd29ybGQ=?=
    # Returns decoded string
```

- Uses `email.header.decode_header` for proper decoding
- Handles various character encodings (UTF-8, ISO-8859-1, etc.)
- Gracefully falls back to UTF-8 with error ignore

### 5. Body Extraction

```python
def extract_body(msg):
    # For multipart emails: finds first text/plain part
    # For simple emails: decodes payload directly
```

- Prioritizes `text/plain` content over HTML
- Skips attachment parts
- Handles nested multipart containers

### 6. Deduplication

```python
cursor.execute("""
    INSERT OR IGNORE INTO emails
    (message_id, sender, subject, date, body)
    VALUES (?, ?, ?, ?, ?)
""", (...))
```

- Uses `INSERT OR IGNORE` to skip duplicates
- Message-ID serves as unique identifier
- Safe for re-running on existing data

---

## Project Structure

```
.
├── fetch_yahoo.py    # Main script (configuration + logic)
├── emails.db         # SQLite database (created on first run)
└── README.md         # This file
```

---

## Limitations

| Limitation | Description |
|------------|-------------|
| INBOX only | Script only fetches from INBOX folder |
| No pagination | Fetches all emails at once |
| Plain text only | Does not extract HTML or attachments |
| No delete/archive | Read-only, no email management |
| No search criteria | Uses `ALL` filter, no date/content filters |

---

## Extending the Script

### Fetch from a Specific Date Range

```python
from datetime import datetime, timedelta

# Emails from last 7 days
date_threshold = (datetime.now() - timedelta(days=7)).strftime("%d-%b-%Y")
status, messages = mail.search(None, f'SINCE {date_threshold}')
```

### Add HTML Body Extraction

```python
def extract_body(msg):
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/html":
                try:
                    body = part.get_payload(decode=True).decode(errors="ignore")
                    break
                except:
                    pass
    return body
```

### Add Sender/Subject Filtering

```python
# Only fetch emails from specific sender
status, messages = mail.search(None, 'FROM "newsletter@example.com"')

# Only fetch emails with specific word in subject
status, messages = mail.search(None, 'SUBJECT "order"')
```

### Export to CSV

```python
import csv

def export_to_csv():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    with open('emails_export.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['ID', 'Sender', 'Subject', 'Date', 'Body'])
        
        cursor.execute("SELECT id, sender, subject, date, body FROM emails")
        for row in cursor.fetchall():
            writer.writerow(row)
    
    conn.close()
```

---

## Troubleshooting

### Authentication Failed

```
imaplib.error: [AUTHENTICATIONFAILED] Authentication failed
```

**Cause**: Wrong password or using account password instead of App Password.

**Solution**: Generate a new App Password from Yahoo Account Security settings.

### Connection Timeout

```
TimeoutError: [WinError 10060] A connection attempt failed
```

**Cause**: Network issue or firewall blocking port 993.

**Solution**: 
- Check internet connection
- Verify port 993 is not blocked
- Try from a different network

### Empty Database After Run

**Cause**: 
- Wrong email address configured
- INBOX is empty
- IMAP not enabled on Yahoo account

**Solution**:
- Verify credentials by logging into Yahoo Mail in browser
- Enable IMAP in Yahoo Mail settings: Settings → See all settings → Mailboxes → IMAP

### Unicode Decode Errors

**Cause**: Emails with unsupported character encodings.

**Solution**: The script already uses `errors='ignore'` which silently drops problematic characters. For more control, use `errors='replace'` instead.

---

## Security Notes

| Concern | Recommendation |
|---------|----------------|
| Credentials | Never commit `fetch_yahoo.py` with real credentials to version control |
| App Password | Treat it like a regular password — it grants full inbox access |
| Database | The `emails.db` file contains email content; secure accordingly |
| IMAP | Yahoo may block access after too many connections; add delays if scraping large mailboxes |

### Using Environment Variables

For safer credential handling:

```python
import os

EMAIL = os.environ.get("YAHOO_EMAIL")
APP_PASSWORD = os.environ.get("YAHOO_APP_PASSWORD")
```

Then set environment variables:

```bash
# Linux/macOS
export YAHOO_EMAIL="your_email@yahoo.com"
export YAHOO_APP_PASSWORD="your_app_password"

# Windows (CMD)
set YAHOO_EMAIL=your_email@yahoo.com
set YAHOO_APP_PASSWORD=your_app_password
```

---

## Yahoo IMAP Settings

| Setting | Value |
|---------|-------|
| Server | `imap.mail.yahoo.com` |
| Port | `993` (SSL required) |
| Connection | IMAP4 over SSL |
| Authentication | App Password (not account password) |

---

## License

Free to use and modify. No external dependencies required.
