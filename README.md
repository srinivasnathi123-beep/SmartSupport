# Smart Support Agent

LangGraph-style support agent scaffold for resolving B2B support tickets with KB, CRM, email parsing, web-search fallback, memory, and escalation paths.

This implementation is runnable in mock mode, but the mock seams have live provider paths:

- Nebius OpenAI-compatible chat models for intake, synthesis, and context compression
- Milvus Lite/Cloud plus OpenAI embeddings for KB and resolved-ticket retrieval
- Tavily for web search
- O365 Outlook polling for unread email and attachments
- OpenAI Whisper, PyMuPDF, pandas, and Nebius vision for attachment parsing
- LangGraph `StateGraph` orchestration with local file checkpoint persistence
- Outlook delivery for responses and escalation briefs

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m vector_store.seeder
python main.py --mock --ticket-id INC0001001
```

## Live Integration Settings

Set these environment variables in `.env` before running without `--mock`:

```powershell
NEBIUS_API_KEY=...
NEBIUS_BASE_URL=https://api.studio.nebius.com/v1
ORCHESTRATOR_MODEL=meta-llama/Meta-Llama-3.1-70B-Instruct
WORKER_MODEL=meta-llama/Meta-Llama-3.1-8B-Instruct
VISION_MODEL=Qwen/Qwen2-VL-72B-Instruct

OPENAI_API_KEY=...
TAVILY_API_KEY=...

OUTLOOK_EMAIL=srinivasnathi@hotmail.com
OUTLOOK_CLIENT_ID=...
OUTLOOK_CLIENT_SECRET=...
OUTLOOK_TENANT_ID=common
OUTLOOK_REPLY_TO=Srinivas.nathi@gmail.com
```

Use `USE_MOCK_VECTOR_STORE=true` or `USE_MOCK_WEB_SEARCH=true` to force local fallback behavior while testing.

Run all mock tickets:

```powershell
python main.py --mock
```

Outputs are written to:

- `output/responses/`
- `output/escalations/`
- `memory/sessions/`

## Notes

- Model names, thresholds, paths, and collection names live in `config.py`.
- Vector retrieval uses Milvus/OpenAI embeddings when configured and falls back to deterministic token similarity for local runs.
- The email node only runs when a ticket includes attachments or audio.
- Web search only runs when KB confidence is below the configured threshold.
- Escalation never writes customer-facing response text.
