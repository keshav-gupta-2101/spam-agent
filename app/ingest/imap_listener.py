"""
app/ingest/imap_listener.py
────────────────────────────
Polls an IMAP mailbox for new (UNSEEN) messages, sends each one through the
/triage endpoint, then moves the email to the appropriate folder:

  QUARANTINE  → moves to IMAP folder defined by IMAP_SPAM_FOLDER
  DELIVER     → marks as Seen, stays in INBOX
  UNCERTAIN   → moves to IMAP_REVIEW_FOLDER for analyst review

Configure via .env:
  IMAP_HOST, IMAP_PORT, IMAP_USER, IMAP_PASSWORD
  IMAP_INBOX=INBOX
  IMAP_SPAM_FOLDER=Spam
  IMAP_REVIEW_FOLDER=NeedsReview
  AGENT_TRIAGE_URL=http://localhost:8000/triage
  IMAP_POLL_INTERVAL=30   (seconds between polls)
"""

import imaplib
import email
import time
import logging
import os
import httpx
import asyncio

logger = logging.getLogger("imap_listener")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

# ─── Config ───────────────────────────────────────────────────────────────────
IMAP_HOST         = os.getenv("IMAP_HOST", "imap.yourdomain.com")
IMAP_PORT         = int(os.getenv("IMAP_PORT", "993"))
IMAP_USER         = os.getenv("IMAP_USER", "security@yourdomain.com")
IMAP_PASSWORD     = os.getenv("IMAP_PASSWORD", "changeme")
IMAP_INBOX        = os.getenv("IMAP_INBOX", "INBOX")
IMAP_SPAM_FOLDER  = os.getenv("IMAP_SPAM_FOLDER", "Spam")
IMAP_REVIEW_FOLDER= os.getenv("IMAP_REVIEW_FOLDER", "NeedsReview")
TRIAGE_URL        = os.getenv("AGENT_TRIAGE_URL", "http://localhost:8000/triage")
POLL_INTERVAL     = int(os.getenv("IMAP_POLL_INTERVAL", "30"))


def _connect() -> imaplib.IMAP4_SSL:
    """Opens an authenticated IMAP SSL connection."""
    mail = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT)
    mail.login(IMAP_USER, IMAP_PASSWORD)
    return mail


def _ensure_folder(mail: imaplib.IMAP4_SSL, folder: str):
    """Creates a folder if it doesn't exist."""
    result, _ = mail.select(folder)
    if result != "OK":
        mail.create(folder)
        logger.info(f"Created IMAP folder: {folder}")


def _raw_email(mail: imaplib.IMAP4_SSL, uid: bytes) -> str:
    """Fetches raw RFC-822 bytes for a given UID and decodes to str."""
    _, data = mail.uid("FETCH", uid, "(RFC822)")
    raw_bytes = data[0][1]
    return raw_bytes.decode("utf-8", errors="ignore")


def _move_to_folder(mail: imaplib.IMAP4_SSL, uid: bytes, folder: str):
    """Copies email to target folder then deletes from INBOX."""
    mail.uid("COPY", uid, folder)
    mail.uid("STORE", uid, "+FLAGS", "\\Deleted")
    mail.expunge()


async def _triage(raw_email_text: str) -> dict:
    """POSTs raw email text to the local triage endpoint."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(TRIAGE_URL, json={"email_raw": raw_email_text})
        response.raise_for_status()
        return response.json()


def process_unseen(mail: imaplib.IMAP4_SSL):
    """Fetches all UNSEEN messages, triages them, and routes accordingly."""
    mail.select(IMAP_INBOX)
    _, uids = mail.uid("SEARCH", None, "UNSEEN")

    uid_list = uids[0].split()
    if not uid_list:
        logger.debug("No new messages.")
        return

    logger.info(f"Found {len(uid_list)} new message(s).")

    for uid in uid_list:
        try:
            raw = _raw_email(mail, uid)
            result = asyncio.run(_triage(raw))

            action       = result.get("action", "UNCERTAIN")
            email_id     = result.get("email_id", uid.decode())
            probability  = result.get("spam_probability", 0.0)
            explanation  = result.get("explanation", "")

            logger.info(f"[{email_id}] action={action} p={probability:.2f}")

            if action == "QUARANTINE":
                _move_to_folder(mail, uid, IMAP_SPAM_FOLDER)
                logger.info(f"  → Moved to {IMAP_SPAM_FOLDER}")
            elif action == "UNCERTAIN":
                _move_to_folder(mail, uid, IMAP_REVIEW_FOLDER)
                logger.info(f"  → Moved to {IMAP_REVIEW_FOLDER} for review")
            else:  # DELIVER
                # Mark as seen and leave in INBOX
                mail.uid("STORE", uid, "+FLAGS", "\\Seen")
                logger.info(f"  → Marked as safe, left in {IMAP_INBOX}")

        except Exception as exc:
            logger.error(f"Failed to process UID {uid}: {exc}")


def run_listener():
    """Main polling loop. Reconnects on failure."""
    logger.info(f"IMAP listener starting — polling {IMAP_HOST} every {POLL_INTERVAL}s")

    while True:
        try:
            mail = _connect()
            _ensure_folder(mail, IMAP_SPAM_FOLDER)
            _ensure_folder(mail, IMAP_REVIEW_FOLDER)
            logger.info("IMAP connected ✓")

            while True:
                process_unseen(mail)
                time.sleep(POLL_INTERVAL)

        except Exception as exc:
            logger.error(f"IMAP connection error: {exc}. Reconnecting in 60s…")
            time.sleep(60)


if __name__ == "__main__":
    run_listener()
