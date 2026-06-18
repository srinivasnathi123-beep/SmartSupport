import json

from config import NEBIUS_API_KEY, NEBIUS_BASE_URL, ORCHESTRATOR_MODEL, WORKER_MODEL
from integrations.retry import with_retry


class NebiusLLM:
    def __init__(self, model: str = WORKER_MODEL):
        from openai import OpenAI

        self.model = model
        self.client = OpenAI(api_key=NEBIUS_API_KEY, base_url=NEBIUS_BASE_URL) if NEBIUS_API_KEY else None

    @property
    def available(self) -> bool:
        return self.client is not None

    def text(self, system: str, prompt: str, temperature: float = 0.2) -> str:
        if not self.client:
            raise RuntimeError("NEBIUS_API_KEY is not configured")

        def call() -> str:
            response = self.client.chat.completions.create(
                model=self.model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
            )
            return response.choices[0].message.content or ""

        return with_retry(call)

    def json(self, system: str, prompt: str, fallback: dict) -> dict:
        try:
            content = self.text(system, prompt)
            start = content.find("{")
            end = content.rfind("}") + 1
            return json.loads(content[start:end]) if start >= 0 and end > start else fallback
        except Exception:
            return fallback


def orchestrator_llm() -> NebiusLLM:
    return NebiusLLM(ORCHESTRATOR_MODEL)


def worker_llm() -> NebiusLLM:
    return NebiusLLM(WORKER_MODEL)
