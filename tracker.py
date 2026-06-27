"""
Job Application Tracker
Scans Gmail for job-related emails and stores them in SQLite.
"""
import os
import re
import sqlite3
import base64
import json
from datetime import datetime
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
DB_PATH = "applications.db"

# Keywords for classification
PATTERNS = {
    "offer":     ["offer letter", "congratulations", "pleased to offer", "job offer"],
    "interview": ["interview", "schedule a call", "speak with you", "next steps", "meet with"],
    "rejected":  ["unfortunately", "not moving forward", "other candidates", "position has been filled", "not selected"],
    "applied":   ["application received", "thank you for applying", "we received your application", "successfully submitted"],
}


def get_gmail_service():
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as f:
            f.write(creds.to_json())
    return build("gmail", "v1", credentials=creds)


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id TEXT PRIMARY KEY,
            company TEXT,
            role TEXT,
            status TEXT,
            date TEXT,
            subject TEXT,
            snippet TEXT
        )
    """)
    conn.commit()
    return conn


def classify_status(text: str) -> str:
    text_lower = text.lower()
    for status, keywords in PATTERNS.items():
        if any(kw in text_lower for kw in keywords):
            return status
    return "applied"


def extract_company(subject: str, sender: str) -> str:
    # Try to get company from sender domain
    match = re.search(r"@([\w.-]+)\.", sender)
    if match:
        domain = match.group(1)
        # Strip common email services
        if domain not in ["gmail", "yahoo", "hotmail", "outlook", "workday", "greenhouse", "lever"]:
            return domain.replace("-", " ").title()
    # Try subject line
    for prefix in ["from ", "at ", "with "]:
        idx = subject.lower().find(prefix)
        if idx != -1:
            rest = subject[idx + len(prefix):].split()[0]
            return rest.strip(".,!").title()
    return "Unknown"


def extract_role(subject: str) -> str:
    # Common role patterns in subject lines
    patterns = [
        r"(?:for|re:|position|role)[\s:]+(.+?)(?:\s*[-|@]|$)",
        r"(.+?)\s+(?:position|role|opportunity|opening)",
    ]
    for p in patterns:
        m = re.search(p, subject, re.IGNORECASE)
        if m:
            return m.group(1).strip()[:80]
    return subject[:80]


def sync_emails(max_results: int = 200):
    service = get_gmail_service()
    conn = init_db()
    cursor = conn.cursor()

    # Fetch existing IDs to skip
    existing = {row[0] for row in cursor.execute("SELECT id FROM applications")}

    query = "subject:(application OR interview OR offer OR rejected OR position OR opportunity)"
    results = service.users().messages().list(
        userId="me", q=query, maxResults=max_results
    ).execute()

    messages = results.get("messages", [])
    new_count = 0

    for msg_meta in messages:
        msg_id = msg_meta["id"]
        if msg_id in existing:
            continue

        msg = service.users().messages().get(
            userId="me", id=msg_id, format="metadata",
            metadataHeaders=["Subject", "From", "Date"]
        ).execute()

        headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
        subject = headers.get("Subject", "")
        sender = headers.get("From", "")
        date_str = headers.get("Date", "")
        snippet = msg.get("snippet", "")

        # Parse date
        try:
            date = datetime.strptime(date_str[:25].strip(), "%a, %d %b %Y %H:%M:%S").strftime("%Y-%m-%d")
        except Exception:
            date = datetime.now().strftime("%Y-%m-%d")

        status = classify_status(subject + " " + snippet)
        company = extract_company(subject, sender)
        role = extract_role(subject)

        cursor.execute(
            "INSERT OR IGNORE INTO applications VALUES (?, ?, ?, ?, ?, ?, ?)",
            (msg_id, company, role, status, date, subject, snippet[:200])
        )
        new_count += 1

    conn.commit()
    conn.close()
    print(f"✅ Synced {new_count} new emails. Total in DB: {len(existing) + new_count}")


if __name__ == "__main__":
    sync_emails()
