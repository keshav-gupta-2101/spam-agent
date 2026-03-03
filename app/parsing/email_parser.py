import email
from bs4 import BeautifulSoup

def parse_raw_email(raw_content: str) -> dict:
    """
    Parses raw SMTP/IMAP email text.
    Strips HTML and returns plain text alongside headers.
    """
    msg = email.message_from_string(raw_content)
    body = ""
    
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            # Only process text components
            if content_type in ["text/plain", "text/html"]:
                payload = part.get_payload(decode=True)
                if payload:
                    payload_str = payload.decode(errors="ignore")
                    if content_type == "text/html":
                        payload_str = BeautifulSoup(payload_str, "html.parser").get_text(separator=" ")
                    body += payload_str + "\n"
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            body = payload.decode(errors="ignore")
            if msg.get_content_type() == "text/html":
                body = BeautifulSoup(body, "html.parser").get_text(separator=" ")

    return {
        "sender": msg.get("From", ""),
        "subject": msg.get("Subject", ""),
        "date": msg.get("Date", ""),
        "message_id": msg.get("Message-ID", ""),
        "body_text": body.strip()
    }
