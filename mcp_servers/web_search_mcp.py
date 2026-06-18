from config import TAVILY_API_KEY, USE_MOCK_WEB_SEARCH
from integrations.retry import with_retry
from mcp_servers.base import BaseMCPServer


class WebSearchMCPServer(BaseMCPServer):
    STATUS_PAGES = {
        "Salesforce": "https://status.salesforce.com/",
        "AWS": "https://health.aws.amazon.com/health/status",
        "Stripe": "https://status.stripe.com/",
        "FedEx": "https://www.fedex.com/en-us/service-alerts.html",
        "UPS": "https://www.ups.com/us/en/support/shipping-support/service-alerts.page",
        "Twilio": "https://status.twilio.com/",
    }

    def get_tools(self) -> list:
        return [self.search_web, self.fetch_status_page]

    def search_web(self, query: str) -> list[dict]:
        if TAVILY_API_KEY and not USE_MOCK_WEB_SEARCH:
            def call() -> list[dict]:
                import requests

                response = requests.post(
                    "https://api.tavily.com/search",
                    json={
                        "api_key": TAVILY_API_KEY,
                        "query": query,
                        "search_depth": "basic",
                        "max_results": 5,
                        "include_answer": False,
                    },
                    timeout=20,
                )
                response.raise_for_status()
                payload = response.json()
                return [
                    {
                        "title": item.get("title"),
                        "url": item.get("url"),
                        "snippet": item.get("content", ""),
                        "score": item.get("score"),
                    }
                    for item in payload.get("results", [])
                ]

            return with_retry(call)
        if "fedex" in query.lower():
            return [
                {
                    "title": "FedEx service alerts",
                    "url": self.STATUS_PAGES["FedEx"],
                    "snippet": "Recent FedEx API and carrier service alerts may affect shipment rating and tracking calls.",
                    "published_within_hours": 2,
                }
            ]
        return []

    def fetch_status_page(self, service_name: str) -> dict:
        url = self.STATUS_PAGES.get(service_name)
        return {"service_name": service_name, "url": url, "status": "unknown" if url else "not_found"}
