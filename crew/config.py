import os

from dotenv import load_dotenv
from google.adk.models.lite_llm import LiteLlm
from google.genai import types

load_dotenv()

BASE_URL = os.getenv("LEHMUS_BASE_URL", "https://api.lehmus-ai.oulu.fi/v1")
MODEL_ID = os.getenv("LEHMUS_MODEL", "azsydsttjnlbfjbgqnwd")
MAX_LLM_CALLS = int(os.getenv("MAX_LLM_CALLS", "80"))
MAX_TOOL_CALLS = int(os.getenv("MAX_TOOL_CALLS", "60"))


def make_model(model_id: str | None = None) -> LiteLlm:
    api_key = os.getenv("LEHMUS_API_KEY")
    if not api_key:
        raise RuntimeError("LEHMUS_API_KEY is not set. Copy .env.example to .env and fill it in.")
    return LiteLlm(
        model=f"openai/responses/{model_id or MODEL_ID}",
        api_base=BASE_URL,
        api_key=api_key,
        num_retries=3,
        timeout=180,
    )


def gen_config() -> types.GenerateContentConfig:
    return types.GenerateContentConfig(temperature=0.1)