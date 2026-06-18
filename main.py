import argparse

from ingestion.mock_trigger import submit
from ingestion.outlook_poller import OutlookPoller


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mock", action="store_true", help="Run tickets from mock_data/servicenow_tickets.json")
    parser.add_argument("--ticket-id", help="Run one mock ticket id, for example INC0001001")
    args = parser.parse_args()

    if args.mock or args.ticket_id:
        submit(args.ticket_id)
        return

    OutlookPoller().start()


if __name__ == "__main__":
    main()
