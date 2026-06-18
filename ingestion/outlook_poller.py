import time
from datetime import datetime
from pathlib import Path

from config import OUTLOOK_EMAIL, OUTLOOK_FOLDER, OUTLOOK_POLL_INTERVAL, TEMP_ATTACHMENT_DIR
from ingestion.runner import run
from integrations.outlook_mailer import outlook_account
from models.ticket import RawTicket

# Senders that should never be treated as support tickets
BLOCKED_SENDER_KEYWORDS = [
    "noreply",
    "no-reply",
    "donotreply",
    "do-not-reply",
    "notifications",
    "accountprotection",
    "microsoft.com",
    "microsoftemail.com",
    "account-security",
    "mailer-daemon",
    "postmaster",
]


class OutlookPoller:
    def __init__(self, interval_seconds: int = OUTLOOK_POLL_INTERVAL):
        self.interval_seconds = interval_seconds

    def _is_blocked_sender(self, sender: str) -> bool:
        sender_lower = sender.lower()
        return any(keyword in sender_lower for keyword in BLOCKED_SENDER_KEYWORDS)

    def _ticket_from_message(self, message) -> RawTicket:
        attachment_dir = Path(TEMP_ATTACHMENT_DIR) / message.object_id
        attachment_dir.mkdir(parents=True, exist_ok=True)
        attachment_paths: list[str] = []
        audio_path: str | None = None
        for attachment in message.attachments:
            attachment.save(location=str(attachment_dir))
            saved = attachment_dir / attachment.name
            suffix = saved.suffix.lower()
            if suffix in {".mp3", ".wav", ".m4a", ".aac", ".ogg"}:
                audio_path = str(saved)
            else:
                attachment_paths.append(str(saved))

        sender = getattr(message.sender, "address", "") or "unknown"
        ticket_id = f"OUTLOOK-{message.object_id[-8:]}"
        body = message.body or message.get_body_text() or ""
        return RawTicket(
            ticket_id=ticket_id,
            customer_id=sender,
            channel="email",
            body_text=f"Subject: {message.subject}\nFrom: {sender}\n\n{body}",
            attachment_paths=attachment_paths,
            audio_path=audio_path,
            timestamp=message.received or datetime.utcnow(),
            session_count=1,
        )

    def _poll_folder_query(self, folder, query: str) -> int:
        processed = 0
        for message in folder.get_messages(query=query, download_attachments=True, limit=25):
            sender = getattr(message.sender, "address", "") or ""
            if self._is_blocked_sender(sender):
                print(f"[Poller] Skipping system/noreply email from: {sender}")
                message.mark_as_read()
                continue
            ticket = self._ticket_from_message(message)
            run(ticket)
            message.mark_as_read()
            processed += 1
        return processed

    def poll_once(self) -> int:
        account = outlook_account()
        mailbox = account.mailbox(resource=OUTLOOK_EMAIL)
        folder = mailbox.get_folder(folder_name=OUTLOOK_FOLDER)
        processed = 0
        # Poll both Focused and Other tabs — Hotmail splits unread emails
        # across two virtual inboxes when Focused Inbox is enabled
        for inference in ("focused", "other"):
            query = f"isRead eq false and inferenceClassification eq '{inference}'"
            processed += self._poll_folder_query(folder, query)
        return processed

    def start(self) -> None:
        while True:
            self.poll_once()
            time.sleep(self.interval_seconds)
