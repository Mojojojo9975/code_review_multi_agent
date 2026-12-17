"""Step 1 - run this first (University network or VPN).

Checks that the Lehmus endpoint works, that each candidate model can do a tool call
through ADK, and prints which model you should put in .env as LEHMUS_MODEL.
"""
import asyncio
import sys

from google.adk.agents import Agent
from google.adk.runners import InMemoryRunner
from google.genai import types

from crew.config import make_model

CANDIDATES = {
    "gpt-oss-120b": "azsydsttjnlbfjbgqnwd",
    "qwen3.8-27b": "Qwen3.8-27B",
    "qwen3.6-35b-a3b": "ctraxdkjuwfrlivzrhgt",
    "gemma4-31b": "jwwqblcgkizlhxjjbkcp",
    "gemma4-26b-moe": "wnofibsjlomanbprgbdp",
}

CALLED = []


def get_magic_number(topic: str) -> dict:
    """Return the magic number for a topic.

    Args:
        topic: Any short topic word.
    """
    CALLED.append(topic)
    return {"topic": topic, "magic_number": 4217}


async def try_model(name: str, model_id: str) -> bool:
    CALLED.clear()
    agent = Agent(
        name="probe",
        model=make_model(model_id),
        instruction="Always call get_magic_number for the topic the user gives, then tell the user the number.",
        tools=[get_magic_number],
    )
    runner = InMemoryRunner(agent=agent, app_name="probe")
    session = await runner.session_service.create_session(app_name="probe", user_id="u")
    answer = ""
    async for ev in runner.run_async(
        user_id="u", session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text="What is the magic number for apples?")]),
    ):
        if ev.is_final_response() and ev.content and ev.content.parts:
            answer = "".join(p.text or "" for p in ev.content.parts)
    ok = bool(CALLED) and "4217" in answer
    print(f"{'OK  ' if ok else 'FAIL'} {name:18} tool_called={bool(CALLED)} answer={answer.strip()[:60]!r}")
    return ok


async def main():
    wanted = sys.argv[1:] or list(CANDIDATES)
    good = []
    for name in wanted:
        try:
            if await try_model(name, CANDIDATES[name]):
                good.append(name)
        except Exception as e:
            print(f"FAIL {name:18} {type(e).__name__}: {str(e)[:150]}")
    print("\nModels that can do tool calls:", good or "none")
    if good:
        print(f"Put this in .env ->  LEHMUS_MODEL={CANDIDATES[good[0]]}")


if __name__ == "__main__":
    asyncio.run(main())
