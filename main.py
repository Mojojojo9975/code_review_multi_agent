"""Run the code review crew.

Examples:
  python main.py --target samples/buggy_app
  python main.py --target samples/buggy_app --interactive
  python main.py --target samples/buggy_app --mode single
"""
import argparse
import asyncio
import json
import time
from pathlib import Path

from crew.runner import run_review

ICON = {"critical": "[CRIT]", "high": "[HIGH]", "medium": "[MED ]", "low": "[LOW ]"}


def human_review(findings: list[dict]) -> list[dict]:
    """Human in the loop: accept or reject each finding."""
    print("\nHuman review: [a]ccept, [r]eject, [Enter] skip\n")
    decisions = []
    for f in findings:
        print(f"{ICON.get(f['severity'], '[?]')} {f['file']}:{f['line']}  {f['title']}")
        answer = input("  decision> ").strip().lower()
        decisions.append({**f, "human": {"a": "accepted", "r": "rejected"}.get(answer, "skipped")})
    judged = [d for d in decisions if d["human"] != "skipped"]
    if judged:
        rate = sum(d["human"] == "accepted" for d in judged) / len(judged)
        print(f"\nHuman acceptance rate: {rate:.0%} ({len(judged)} judged)")
    return decisions


def print_report(result: dict):
    if not result["report"]:
        print("Could not parse a valid report.")
        print("Parse error:", result["parse_error"], "| Run error:", result["run_error"])
        print("Raw output:\n", result["raw_output"][:2000])
        return
    rep = result["report"]
    print("\n=== CODE REVIEW REPORT ===")
    print(rep["summary"], "\n")
    for f in rep["findings"]:
        print(f"{ICON.get(f['severity'], '[?]')} {f['file']}:{f['line']} ({f['category']}) {f['title']}")
        print(f"      fix: {f['recommendation']}")


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="samples/buggy_app", help="Folder to review (read-only)")
    ap.add_argument("--mode", choices=["multi", "single"], default="multi")
    ap.add_argument("--interactive", action="store_true", help="Human reviews each finding")
    ap.add_argument("--model", default=None, help="Lehmus API model id")
    a = ap.parse_args()
    if not Path(a.target).is_dir():
        raise SystemExit(f"Target folder not found: {a.target}")
    print(f"Reviewing {a.target} with mode={a.mode} ...")
    result = await run_review(a.target, a.mode, a.model)
    print_report(result)
    if a.interactive and result["report"]:
        result["human_review"] = human_review(result["report"]["findings"])
    print("\nMetrics:", json.dumps(result["metrics"], indent=2))
    out = Path("reports")
    out.mkdir(exist_ok=True)
    path = out / f"review-{time.strftime('%Y%m%d-%H%M%S')}.json"
    path.write_text(json.dumps(result, indent=2, default=str))
    print(f"Saved {path}")


if __name__ == "__main__":
    asyncio.run(main())
