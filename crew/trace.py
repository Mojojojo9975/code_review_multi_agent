import time
from dataclasses import dataclass, field


@dataclass
class Trace:
    started: float = field(default_factory=time.time)
    tool_calls: list = field(default_factory=list)
    llm_calls: dict = field(default_factory=dict)
    prompt_tokens: int = 0
    output_tokens: int = 0
    injection_flags: list = field(default_factory=list)
    blocked_calls: list = field(default_factory=list)

    def summary(self) -> dict:
        return {
            "seconds": round(time.time() - self.started, 1),
            "tool_calls_total": len(self.tool_calls),
            "tool_calls_by_agent": _count(c["agent"] for c in self.tool_calls),
            "tool_calls_by_tool": _count(c["tool"] for c in self.tool_calls),
            "tool_errors": sum(1 for c in self.tool_calls if c["error"]),
            "llm_calls_total": sum(self.llm_calls.values()),
            "llm_calls_by_agent": dict(self.llm_calls),
            "prompt_tokens": self.prompt_tokens,
            "output_tokens": self.output_tokens,
            "injection_flags": len(self.injection_flags),
            "blocked_calls": len(self.blocked_calls),
        }


def _count(items):
    out = {}
    for i in items:
        out[i] = out.get(i, 0) + 1
    return out


CURRENT = Trace()


def reset() -> Trace:
    global CURRENT
    CURRENT = Trace()
    return CURRENT
