"""Re-score a saved eval JSON with the current ground truth (no LLM calls needed).

Usage: python evals/rescore.py reports/eval-XXXX.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evals.run_eval import SAMPLE, build_table  # noqa: E402
from evals.scoring import load_truth, score  # noqa: E402

if __name__ == "__main__":
    results = json.loads(Path(sys.argv[1]).read_text())
    truth = load_truth(str(SAMPLE))
    for runs in results.values():
        for r in runs:
            r["score"] = score(r["report"], truth)
    print(build_table(results))
    for mode, runs in results.items():
        for i, r in enumerate(runs, 1):
            s = r["score"]
            print(f"{mode} run {i}: TP={s['tp']} FP={s['fp']} FN={s['fn']} missed={s['missed']} fps={s['false_positives']}")
