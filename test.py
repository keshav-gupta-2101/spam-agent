import httpx

email_payload = """From: test@scam.to
Subject: URGENT! Claim Your Prize
Content-Type: text/plain

CONGRATULATIONS! Click this link to claim your free $1000 gift card immediately! Warning: This offer expires in 5 minutes! http://scam.link.io"""

print("Sending payload to /triage endpoint...")
r = httpx.post("http://127.0.0.1:8000/triage", json={"email_raw": email_payload})
print("\nResponse from Server:")
print(r.json())
