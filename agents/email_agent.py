import base64
import re
from pathlib import Path

from config import OPENAI_API_KEY, PDF_MIN_TEXT_CHARS, VISION_MODEL, WHISPER_MODEL
from integrations.nebius_llm import NebiusLLM
from integrations.retry import with_retry
from models.agent_result import AgentResult
from orchestrator.state import SupportAgentState


def _extract_text_file(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def _extract_pdf(path: Path) -> str:
    import fitz

    doc = fitz.open(path)
    text = "\n".join(page.get_text() for page in doc)
    if len(text.strip()) >= PDF_MIN_TEXT_CHARS:
        return text
    return f"Scanned PDF detected; raster OCR/vision required for {path.name}."


def _extract_table(path: Path) -> tuple[str, int]:
    import pandas as pd

    if path.suffix.lower() == ".csv":
        frame = pd.read_csv(path)
    else:
        frame = pd.read_excel(path)
    return frame.head(20).to_csv(index=False), len(frame)


def _transcribe_audio(path: Path) -> str | None:
    if not OPENAI_API_KEY:
        return None
    from openai import OpenAI

    client = OpenAI(api_key=OPENAI_API_KEY)

    def call() -> str:
        with path.open("rb") as handle:
            transcript = client.audio.transcriptions.create(model=WHISPER_MODEL, file=handle)
        return transcript.text

    return with_retry(call)


def _describe_image(path: Path) -> str | None:
    llm = NebiusLLM(VISION_MODEL)
    if not llm.available:
        return None
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    prompt = (
        "Describe this support-ticket attachment. Focus on visible errors, timestamps, "
        f"modules, request ids, and status codes. Image base64: {encoded[:12000]}"
    )
    return llm.text("You analyze screenshots for B2B support triage.", prompt)


def _error_codes(text: str) -> list[str]:
    return sorted(set(re.findall(r"\b(?:[45]\d{2}|ERR_[A-Z0-9_]+|[A-Z]+-\d+)\b", text)))


def email_agent_node(state: SupportAgentState) -> SupportAgentState:
    extracted_text: list[str] = []
    error_codes: list[str] = []
    affected_modules: list[str] = []
    transaction_counts: dict[str, int] = {}
    failures: list[str] = []

    for path_text in state["ticket"].attachment_paths:
        path = Path(path_text)
        suffix = path.suffix.lower()
        if not path.exists():
            failures.append(f"{path_text}: file not found")
            continue
        try:
            if suffix in {".txt", ".log"}:
                text = _extract_text_file(path)
                extracted_text.append(text)
            elif suffix in {".csv", ".xlsx"}:
                text, row_count = _extract_table(path)
                transaction_counts[path.name] = row_count
                extracted_text.append(text)
            elif suffix == ".pdf":
                extracted_text.append(_extract_pdf(path))
            elif suffix in {".jpg", ".jpeg", ".png", ".webp"}:
                affected_modules.append(path.stem)
                description = _describe_image(path)
                if description:
                    extracted_text.append(description)
            error_codes.extend(_error_codes(extracted_text[-1] if extracted_text else ""))
        except Exception as exc:
            failures.append(f"{path.name}: {exc}")

    if state["ticket"].audio_path:
        audio_path = Path(state["ticket"].audio_path)
        try:
            transcript = _transcribe_audio(audio_path) if audio_path.exists() else None
            extracted_text.append(transcript or "Audio transcript pending: OpenAI Whisper is not configured.")
        except Exception as exc:
            failures.append(f"{audio_path.name}: {exc}")

    state["email_result"] = AgentResult(
        agent="email",
        data={
            "extracted_error_codes": sorted(set(error_codes)),
            "extracted_timestamps": [],
            "affected_modules": affected_modules,
            "transaction_counts": transaction_counts,
            "root_cause_hypothesis": " ".join(extracted_text)[:500] or None,
            "whisper_transcript": " ".join(extracted_text) if state["ticket"].audio_path else None,
            "extracted_text_preview": " ".join(extracted_text)[:2000],
            "failures": failures,
        },
        confidence=0.65 if failures else 0.85,
        status="success" if extracted_text or not failures else "failed",
    )
    return state
