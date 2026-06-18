from __future__ import annotations

from pathlib import Path

from config import OUTLOOK_CLIENT_ID, OUTLOOK_CLIENT_SECRET, OUTLOOK_REPLY_TO
from integrations.retry import with_retry


def outlook_account() -> Account:
    from O365 import Account, FileSystemTokenBackend

    if not OUTLOOK_CLIENT_ID or not OUTLOOK_CLIENT_SECRET:
        raise RuntimeError("OUTLOOK_CLIENT_ID and OUTLOOK_CLIENT_SECRET are required")
    credentials = (OUTLOOK_CLIENT_ID, OUTLOOK_CLIENT_SECRET)
    token_backend = FileSystemTokenBackend(token_path=str(Path(".tokens")), token_filename="o365_token.txt")
    account = Account(credentials, token_backend=token_backend)
    if not account.is_authenticated:
        account.authenticate(requested_scopes=["Mail.ReadWrite", "Mail.Send", "User.Read", "offline_access"])
    return account


def send_support_email(subject: str, body: str, to_address: str = OUTLOOK_REPLY_TO) -> None:
    def call() -> None:
        account = outlook_account()
        message = account.new_message()
        message.to.add(to_address)
        message.subject = subject
        message.body = body
        message.send()

    with_retry(call)
