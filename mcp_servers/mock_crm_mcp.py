import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from config import MOCK_CRM_FILE
from mcp_servers.base import BaseMCPServer


class AccountRecord(BaseModel):
    customer_id: str
    account_tier: str
    arr: int
    sla_threshold_hours: float
    sla_terms: str
    csm_name: str
    csm_email: str
    callback_number: str | None = None


class IncidentRecord(BaseModel):
    incident_id: str
    title: str
    severity: str
    status: str


class TicketRecord(BaseModel):
    ticket_id: str
    customer_id: str
    product_area: str
    problem: str
    resolution: str
    resolution_time_hours: float
    resolution_type: str
    resolution_date: str


class SLABreachResult(BaseModel):
    breach: bool
    ticket_id: str | None = None
    resolution_time_hours: float | None = None
    sla_threshold_hours: float | None = None


class MockCRMMCPServer(BaseMCPServer):
    def __init__(self, data_file: str = MOCK_CRM_FILE):
        data = json.loads(Path(data_file).read_text(encoding="utf-8"))
        self.accounts: dict[str, dict[str, Any]] = data["accounts"]

    def get_tools(self) -> list:
        return [
            self.get_account,
            self.get_open_incidents,
            self.get_ticket_history,
            self.get_ticket,
            self.check_sla_breach,
        ]

    def _unknown_account(self, customer_id: str) -> AccountRecord:
        """Return a safe default record for senders not found in the CRM."""
        return AccountRecord(
            customer_id=customer_id,
            account_tier="unknown",
            arr=0,
            sla_threshold_hours=24,
            sla_terms="Standard 24-hour response",
            csm_name="Unassigned",
            csm_email="support@example.com",
            callback_number=None,
        )

    def get_account(self, customer_id: str) -> AccountRecord:
        if customer_id not in self.accounts:
            return self._unknown_account(customer_id)
        raw = self.accounts[customer_id]["account"]
        return AccountRecord(customer_id=customer_id, **raw)

    def get_open_incidents(self, customer_id: str) -> list[IncidentRecord]:
        if customer_id not in self.accounts:
            return []
        return [IncidentRecord(**item) for item in self.accounts[customer_id]["open_incidents"]]

    def get_ticket_history(self, customer_id: str, limit: int = 10) -> list[TicketRecord]:
        if customer_id not in self.accounts:
            return []
        records = self.accounts[customer_id]["ticket_history"][:limit]
        return [TicketRecord(customer_id=customer_id, **item) for item in records]

    def get_ticket(self, ticket_id: str) -> TicketRecord:
        for customer_id, payload in self.accounts.items():
            for item in payload["ticket_history"]:
                if item["ticket_id"] == ticket_id:
                    return TicketRecord(customer_id=customer_id, **item)
        raise KeyError(f"Ticket not found: {ticket_id}")

    def check_sla_breach(self, customer_id: str) -> SLABreachResult:
        account = self.get_account(customer_id)
        for ticket in self.get_ticket_history(customer_id):
            if ticket.resolution_time_hours > account.sla_threshold_hours:
                return SLABreachResult(
                    breach=True,
                    ticket_id=ticket.ticket_id,
                    resolution_time_hours=ticket.resolution_time_hours,
                    sla_threshold_hours=account.sla_threshold_hours,
                )
        return SLABreachResult(breach=False, sla_threshold_hours=account.sla_threshold_hours)

