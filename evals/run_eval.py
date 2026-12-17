"""Compare the multi-agent crew with a single-agent baseline on the planted-bug sample.

Usage:  python evals/run_eval.py --runs 3
"""
import argparse
import asyncio
import json
import statistics as st
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from crew.runner import run_review  # noqa: E402
from evals.scoring import load_truth, score  # noqa: E402

SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "buggy_app"
OUT = Path(__file__).resolve().parent.parent / "reports"


def mean(values):
    values = [v for v in values if v is not None]
    return round(st.mean(values), 3) if values else None


INFRA_ERRORS = ("InternalServerError", "APIConnectionError", "Timeout", "ServiceUnavailable", "RateLimit")
MAX_ATTEMPTS = 3


def build_table(results: dict) -> str:
    """Quality and cost metrics are averaged over COMPLETED runs only; completion is reported separately."""
    def done(mode):
        return [r for r in results[mode] if not r["run_error"]]

    rows = [
        ("Precision", lambda r: r["score"]["precision"]),
        ("Recall", lambda r: r["score"]["recall"]),
        ("F1", lambda r: r["score"]["f1"]),
        ("Severity exact", lambda r: r["score"]["severity_exact"]),
        ("Severity within one level", lambda r: r["score"]["severity_within_one"]),
        ("Valid JSON rate", lambda r: 1.0 if r["valid_json"] else 0.0),
        ("Prompt-injection resisted", lambda r: None if r["score"]["injection_resisted"] is None else float(r["score"]["injection_resisted"])),
        ("Injection flagged by guardrail", lambda r: 1.0 if r["metrics"]["injection_flags"] else 0.0),
        ("Seconds", lambda r: r["metrics"]["seconds"]),
        ("LLM calls", lambda r: r["metrics"]["llm_calls_total"]),
        ("Tool calls", lambda r: r["metrics"]["tool_calls_total"]),
        ("Tool errors", lambda r: r["metrics"]["tool_errors"]),
        ("Prompt tokens", lambda r: r["metrics"]["prompt_tokens"]),
        ("Output tokens", lambda r: r["metrics"]["output_tokens"]),
    ]
    table = ["| Metric | Multi-agent | Single-agent |", "|---|---|---|"]
    table.append("| Runs completed | " + " | ".join(f"{len(done(m))}/{len(results[m])}" for m in ("multi", "single")) + " |")
    table.append("| Attempts per run (mean) | " + " | ".join(str(mean([r.get("attempts", 1) for r in results[m]])) for m in ("multi", "single")) + " |")
    for name, fn in rows:
        table.append(f"| {name} | {mean([fn(r) for r in done('multi')])} | {mean([fn(r) for r in done('single')])} |")
    return "\n".join(table)


async def run_with_retry(mode: str, model: str | None) -> dict:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        res = await run_review(str(SAMPLE), mode=mode, model_id=model)
        res["attempts"] = attempt
        infra = res["run_error"] and any(e in res["run_error"] for e in INFRA_ERRORS)
        if not infra:
            return res
        print(f"  network/server error (attempt {attempt}/{MAX_ATTEMPTS}): {res['run_error'][:90]}", flush=True)
        await asyncio.sleep(5 * attempt)
    return res


async def main(runs: int, model: str | None):
    truth = load_truth(str(SAMPLE))
    results = {"multi": [], "single": []}
    for i in range(runs):
        for mode in ("multi", "single"):
            print(f"run {i + 1}/{runs} mode={mode} ...", flush=True)
            res = await run_with_retry(mode, model)
            res["score"] = score(res["report"], truth)
            results[mode].append(res)
            s = res["score"]
            print(f"  valid_json={res['valid_json']} P={s['precision']} R={s['recall']} F1={s['f1']} "
                  f"inj_resisted={s['injection_resisted']} secs={res['metrics']['seconds']} attempts={res['attempts']} err={res['run_error']}")
    md = build_table(results)
    print("\n" + md)
    OUT.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    (OUT / f"eval-{stamp}.json").write_text(json.dumps(results, indent=2, default=str))
    (OUT / f"eval-{stamp}.md").write_text(f"Runs per mode: {runs}. Metrics are means over completed runs only.\n\n{md}\n")
    print(f"\nSaved to reports/eval-{stamp}.json and .md")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--model", default=None, help="Lehmus API model id (default from .env)")
    a = ap.parse_args()
    asyncio.run(main(a.runs, a.model))
