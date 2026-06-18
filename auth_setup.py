"""
One-time Outlook authentication setup.
Run this script ONCE to generate a token file that main.py will reuse forever.
Uses the Device Code Flow - no browser redirect required.
"""
import os
from pathlib import Path

import msal
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("OUTLOOK_CLIENT_ID")
TENANT_ID = os.getenv("OUTLOOK_TENANT_ID", "common")
TOKEN_PATH = Path(".tokens")
TOKEN_FILE = TOKEN_PATH / "o365_token.txt"

SCOPES = [
    "https://graph.microsoft.com/Mail.ReadWrite",
    "https://graph.microsoft.com/Mail.Send",
    "https://graph.microsoft.com/User.Read",
]

if not CLIENT_ID:
    raise SystemExit("ERROR: OUTLOOK_CLIENT_ID is not set in your .env file.")

# Use a serializable cache so O365 can read it directly
cache = msal.SerializableTokenCache()

app = msal.PublicClientApplication(
    client_id=CLIENT_ID,
    authority=f"https://login.microsoftonline.com/{TENANT_ID}",
    token_cache=cache,
)

# Start device code flow
flow = app.initiate_device_flow(scopes=SCOPES)
if "user_code" not in flow:
    raise SystemExit(f"ERROR: Could not create device flow: {flow.get('error_description')}")

print("\n" + "=" * 60)
print("  OUTLOOK AUTHENTICATION SETUP")
print("=" * 60)
print(f"\n  1. Open this URL in ANY browser:  https://microsoft.com/devicelogin")
print(f"  2. Enter the code:                {flow['user_code']}")
print(f"\n  Waiting for you to sign in...\n")

# Block until user completes sign-in (timeout: 15 minutes)
result = app.acquire_token_by_device_flow(flow)

if "access_token" not in result:
    raise SystemExit(f"ERROR: Authentication failed: {result.get('error_description')}")

# Save token in MSAL's native SerializableTokenCache format
# This is exactly the format O365's FileSystemTokenBackend reads
TOKEN_PATH.mkdir(exist_ok=True)
TOKEN_FILE.write_text(cache.serialize())

print("=" * 60)
print("  SUCCESS! Token saved to .tokens/o365_token.txt")
print("  You can now run:  python main.py")
print("=" * 60 + "\n")
