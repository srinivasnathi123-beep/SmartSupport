import os

from dotenv import load_dotenv

load_dotenv()

NEBIUS_API_KEY = os.getenv("NEBIUS_API_KEY")
NEBIUS_BASE_URL = os.getenv("NEBIUS_BASE_URL", "https://api.studio.nebius.com/v1")
ORCHESTRATOR_MODEL = os.getenv("ORCHESTRATOR_MODEL", "meta-llama/Meta-Llama-3.1-70B-Instruct")
WORKER_MODEL = os.getenv("WORKER_MODEL", "meta-llama/Meta-Llama-3.1-8B-Instruct")
VISION_MODEL = os.getenv("VISION_MODEL", "Qwen/Qwen2-VL-72B-Instruct")
WHISPER_MODEL = "whisper-1"
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
EMBEDDING_DIMENSIONS = 1536
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

KB_CONFIDENCE_THRESHOLD = 0.65
KB_MIN_TOP_RESULT_SCORE = 0.72
MAX_REPLAN_COUNT = 2
CONTEXT_TOKEN_COMPRESSION_THRESHOLD = 80_000
SESSION_ESCALATION_COUNT = 3
CHURN_RISK_ARR_THRESHOLD = 100_000
CHURN_RISK_INCIDENT_COUNT = 3
CHURN_RISK_ESCALATION_LOOKBACK_DAYS = 90
VECTOR_TOP_K = 5
PDF_MIN_TEXT_CHARS = 200

OUTLOOK_EMAIL = os.getenv("OUTLOOK_EMAIL", "srinivasnathi@hotmail.com")
OUTLOOK_PASSWORD = os.getenv("OUTLOOK_PASSWORD")
OUTLOOK_CLIENT_ID = os.getenv("OUTLOOK_CLIENT_ID")
OUTLOOK_CLIENT_SECRET = os.getenv("OUTLOOK_CLIENT_SECRET")
OUTLOOK_TENANT_ID = os.getenv("OUTLOOK_TENANT_ID", "common")
OUTLOOK_FOLDER = "Inbox"
OUTLOOK_POLL_INTERVAL = 60
OUTLOOK_REPLY_TO = os.getenv("OUTLOOK_REPLY_TO", "Srinivas.nathi@gmail.com")

USE_MOCK_CRM = True
USE_MOCK_VECTOR_STORE = os.getenv("USE_MOCK_VECTOR_STORE", "false").lower() == "true"
USE_MOCK_WEB_SEARCH = os.getenv("USE_MOCK_WEB_SEARCH", "false").lower() == "true"

MILVUS_DB_PATH = "./vector_store/milvus_lite.db"
MILVUS_COLLECTION_KB = "kb_documents"
MILVUS_COLLECTION_TICKETS = "resolved_tickets"

SESSION_DIR = "./memory/sessions"
TEMP_ATTACHMENT_DIR = "./temp/attachments"
ESCALATION_OUTPUT_DIR = "./output/escalations"
RESPONSE_OUTPUT_DIR = "./output/responses"

MOCK_CRM_FILE = "./mock_data/crm_accounts.json"
MOCK_TICKETS_FILE = "./mock_data/servicenow_tickets.json"
KB_SEED_FILE = "./mock_data/kb_documents.md"
