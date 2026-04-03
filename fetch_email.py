import imaplib
import email
import sqlite3
from email.header import decode_header

# =========================
# CONFIG
# =========================
EMAIL = "YOUR_EMAIL"
APP_PASSWORD = "YOUR_APP_PASSWORD" 

IMAP_SERVER = "imap.gmail.com"
IMAP_PORT = 993

DB_NAME = "emails.db"


# =========================
# DATABASE SETUP
# =========================
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id TEXT UNIQUE,
            sender TEXT,
            subject TEXT,
            date TEXT,
            body TEXT
        )
    """)

    conn.commit()
    conn.close()


# =========================
# HELPER FUNCTIONS
# =========================
def decode_mime_words(s):
    if not s:
        return ""
    decoded_parts = decode_header(s)
    result = ""

    for part, encoding in decoded_parts:
        if isinstance(part, bytes):
            result += part.decode(encoding or "utf-8", errors="ignore")
        else:
            result += part

    return result


# def extract_body(msg):
#     body = ""

#     if msg.is_multipart():
#         for part in msg.walk():
#             content_type = part.get_content_type()
#             content_disposition = str(part.get("Content-Disposition"))

#             if content_type == "text/plain" and "attachment" not in content_disposition:
#                 try:
#                     body = part.get_payload(decode=True).decode(errors="ignore")
#                     break
#                 except:
#                     pass
#     else:
#         try:
#             body = msg.get_payload(decode=True).decode(errors="ignore")
#         except:
#             pass

#     return body

def extract_body(msg):
    body = ""

    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            content_disposition = str(part.get("Content-Disposition"))

            try:
                payload = part.get_payload(decode=True)
                if not payload:
                    continue

                # Prefer plain text
                if content_type == "text/plain" and "attachment" not in content_disposition:
                    return payload.decode(errors="ignore")

                # Fallback to HTML if no plain text
                elif content_type == "text/html" and "attachment" not in content_disposition:
                    body = payload.decode(errors="ignore")

            except:
                continue
    else:
        try:
            body = msg.get_payload(decode=True).decode(errors="ignore")
        except:
            pass

    return body


def save_email_to_db(message_id, sender, subject, date, body):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO emails
        (message_id, sender, subject, date, body)
        VALUES (?, ?, ?, ?, ?)
    """, (message_id, sender, subject, date, body))

    conn.commit()
    conn.close()


# =========================
# FETCH EMAILS
# =========================
def fetch_yahoo_emails():
    mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
    mail.login(EMAIL, APP_PASSWORD)

    mail.select("INBOX")

    status, messages = mail.search(None, "ALL")
    email_ids = messages[0].split()

    print(f"Found {len(email_ids)} emails")

    for email_id in email_ids:
        status, msg_data = mail.fetch(email_id, "(RFC822)")

        raw_email = msg_data[0][1]
        msg = email.message_from_bytes(raw_email)

        message_id = msg.get("Message-ID", str(email_id))
        sender = msg.get("From", "")
        subject = decode_mime_words(msg.get("Subject", ""))
        date = msg.get("Date", "")
        body = extract_body(msg)

        save_email_to_db(message_id, sender, subject, date, body)

        print(f"Saved: {subject}")

    mail.logout()


# =========================
# MAIN
# =========================
if __name__ == "__main__":
    init_db()
    fetch_yahoo_emails()
    print("All emails saved successfully.")