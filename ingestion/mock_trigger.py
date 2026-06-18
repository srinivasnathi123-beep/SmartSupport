import argparse
import json
from datetime import datetime
from pathlib import Path

from config import MOCK_TICKETS_FILE
from ingestion.runner import run
from models.ticket import RawTicket


def load_tickets() -> list[RawTicket]:
    data = json.loads(Path(MOCK_TICKETS_FILE).read_text(encoding="utf-8"))
    return [RawTicket(**{**item, "timestamp": datetime.fromisoformat(item["timestamp"])}) for item in data["tickets"]]


def submit(ticket_id: str | None = None) -> None:
    tickets = load_tickets()
    if ticket_id:
        tickets = [ticket for ticket in tickets if ticket.ticket_id == ticket_id]
    if not tickets:
        raise SystemExit(f"No mock ticket found for ticket id: {ticket_id}")
    for ticket in tickets:
        result = run(ticket)
        print(f"{ticket.ticket_id}: {result['outcome']}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticket-id")
    args = parser.parse_args()
    submit(args.ticket_id)


if __name__ == "__main__":
    main()
