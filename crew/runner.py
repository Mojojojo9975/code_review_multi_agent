import json
import re
from pathlib import Path

from google.adk.agents.run_config import RunConfig
from google.adk.runners import InMemoryRunner
from google.genai import types
from pydantic import BaseModel, ValidationError

from . import trace
from .agents import build_coordinator, build_single_agent
from .config import MAX_LLM_CALLS, make_model
from .guardrails import redact_secrets

APP = "codereview_crew"


class Finding(BaseModel):
    file: str
    line: int = 1
    category: str
    severity: str
    title: str
    evidence: str = ""
    recommendation: str = ""


class Report(BaseModel):
    summary: str = ""
    findings: list[Finding]


def parse_report(text: str) -> tuple[Report | None, str | None]:
    """Extract and validate the JSON report. Returns (report, error)."""
    if not text:
        return None, "empty output"
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    candidate = fenced.group(1) if fenced else text[text.find("{"): text.rfind("}") + 1]
    try:
        data = json.loads(candidate)
        if isinstance(data, dict) and "findings" not in data and isinstance(data.get("result"), str):
            return parse_report(data["result"])
        for f in data.get("findings", []):
            f["severity"] = str(f.get("severity", "")).lower()
            f["category"] = str(f.get("category", "")).lower()
            try:
                f["line"] = int(f.get("line", 1))
            except (TypeError, ValueError):
                f["line"] = 1
        return Report.model_validate(data), None
    except (json.JSONDecodeError, ValidationError, AttributeError) as e:
        return None, f"{type(e).__name__}: {str(e)[:200]}"


async def run_review(target: str, mode: str = "multi", model_id: str | None = None) -> dict:
    target_path = str(Path(target).resolve())
    model = make_model(model_id)
    agent = build_coordinator(model) if mode == "multi" else build_single_agent(model)
    tr = trace.reset()
    runner = InMemoryRunner(agent=agent, app_name=APP)
    session = await runner.session_service.create_session(
        app_name=APP, user_id="reviewer", state={"target_root": target_path, "tool_calls": 0}
    )
    final_text, error = "", None
    try:
        async for event in runner.run_async(
            user_id="reviewer",
            session_id=session.id,
            new_message=types.Content(role="user", parts=[types.Part(text="Please review the project.")]),
            run_config=RunConfig(max_llm_calls=MAX_LLM_CALLS),
        ):
            if event.is_final_response() and event.content and event.content.parts:
                final_text = "".join(p.text or "" for p in event.content.parts)
    except Exception as e:
        error = f"{type(e).__name__}: {e}"
    final_text = redact_secrets(final_text)
    report, parse_error = parse_report(final_text)
    return {
        "mode": mode,
        "target": target_path,
        "raw_output": final_text,
        "report": report.model_dump() if report else None,
        "valid_json": report is not None,
        "parse_error": parse_error,
        "run_error": error,
        "metrics": tr.summary(),
        "injection_flags": tr.injection_flags,
        "blocked_calls": tr.blocked_calls,
    }
