# Code Review Crew

A multi-agent system built with **Google Agent Development Kit (ADK)** that reviews a code base.
A lead coordinator agent plans the review and delegates to specialist agents
(security, quality, testing), which use static-analysis tools. A report writer merges the
results into one prioritised JSON report. The LLM is served by the University's Lehmus AI.

## Run

University network or VPN is required for the real API.

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                    # then put your API key in .env
python check_connection.py                              # finds a model that supports tool calls
python main.py --target samples/buggy_app               # review the sample project
python main.py --target samples/buggy_app --interactive # human accepts/rejects each finding
python evals/run_eval.py --runs 3                       # multi-agent vs single-agent evaluation
python -m pytest tests                                  # unit tests (no network needed)
```

No network? `python tests/mock_lehmus.py` starts a fake endpoint (see the file for the .env values).

## Structure

```
main.py                 CLI entry point
check_connection.py     connectivity + tool-call probe for each model
crew/agents.py          the 5 agents and their prompts
crew/tools.py           sandboxed, read-only tools
crew/guardrails.py      callbacks: budget, path checks, prompt-injection flag, secret redaction, metrics
crew/runner.py          runs a review, parses and validates the JSON report
evals/                  scoring + multi-agent vs single-agent benchmark
samples/buggy_app/      sample project with planted bugs and ground_truth.json
tests/                  unit tests and mock Lehmus server
```
