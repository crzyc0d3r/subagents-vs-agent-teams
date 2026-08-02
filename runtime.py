"""A tiny mock agent runtime so both orchestration paradigms run offline.

`MockModel` stands in for an LLM: deterministic, seeded by its inputs. Each
`Agent` owns an isolated context window (a plain list). The runtime tracks how
many characters enter each context, which makes the *context economics* of
sub-agents vs. teams measurable instead of hand-wavy.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Dict, List


def _h(*parts: str) -> int:
    return int.from_bytes(hashlib.sha256("|".join(parts).encode()).digest()[:4], "big")


class MockModel:
    """Deterministic stand-in for an LLM call."""

    def work(self, system_prompt: str, task: str) -> tuple[str, str]:
        """Return (verbose_work_log, distilled_result)."""
        seed = _h(system_prompt, task)
        n_steps = 3 + seed % 4
        steps = [
            f"step {i + 1}: examined aspect {(seed >> (i * 3)) % 9} of '{task[:40]}'"
            for i in range(n_steps)
        ]
        work_log = "\n".join(steps) + "\n" + ("... internal exploration ..." * 8)
        specialty = system_prompt.split(".")[0].lower()
        result = (f"[{specialty}] finding on '{task[:60]}': "
                  f"conclusion #{seed % 97} with confidence {(seed % 30 + 60)}%")
        return work_log, result

    def classify(self, text: str, labels: List[str]) -> str:
        return labels[_h(text) % len(labels)]


@dataclass
class Agent:
    name: str
    system_prompt: str
    tools: List[str] = field(default_factory=list)
    context: List[str] = field(default_factory=list)
    model: MockModel = field(default_factory=MockModel)

    def observe(self, text: str) -> None:
        self.context.append(text)

    def run(self, task: str) -> str:
        """Do a unit of work inside this agent's OWN context window."""
        self.observe(f"TASK: {task}")
        work_log, result = self.model.work(self.system_prompt, task)
        self.observe(work_log)      # the messy exploration stays here
        self.observe(f"RESULT: {result}")
        return result               # only the distilled result leaves

    def context_chars(self) -> int:
        return sum(len(c) for c in self.context)


def context_report(agents: Dict[str, Agent]) -> str:
    lines = [f"{'agent':<22} {'context chars':>14}"]
    for name, a in agents.items():
        lines.append(f"{name:<22} {a.context_chars():>14,}")
    return "\n".join(lines)
