import httpx

print("Testing Text Payload...")
try:
    r1 = httpx.post("http://127.0.0.1:8000/triage", json={"email_raw": "Win $1000 now! Click here!"}, timeout=5.0)
    print(f"Status: {r1.status_code}")
    print(f"Body: {r1.text[:200]}")
except Exception as e:
    print("Exception on text test:", e)

print("\nTesting Empty PDF Payload...")
try:
    r2 = httpx.post("http://127.0.0.1:8000/ui/triage_file", files={"file": ("dummy.pdf", b"%PDF-1.4 empty pdf", "application/pdf")}, timeout=5.0)
    print(f"Status: {r2.status_code}")
    print(f"Body: {r2.text[:200]}")
except Exception as e:
    print("Exception on file test:", e)
