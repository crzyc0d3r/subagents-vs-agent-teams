"""Sub-agents: parallelism through isolation.

A sub-agent is a specialized agent instance with its own system prompt, its
own tool set, a clean isolated context window, and ONE job. When it finishes,
only the final result returns to the parent — never the reasoning chain. The
point is not just parallelism but *compression*: vast exploration distilled
into a clean signal that does not pollute the parent's context.

Hard constraints (enforced here by construction): sub-agents cannot spawn
sub-agents and cannot talk to each other; every result flows back to the
parent, the sole coordinator. The `description` field is the routing signal —
the parent matches the task against it, so keep it specific.
"""
from __future__ import annotations

import itertools
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Dict, List

from runtime import Agent, MockModel


@dataclass
class SubAgentDef:
    name: str
    description: str          # what the parent uses to pick this sub-agent
    system_prompt: str
    tools: List[str] = field(default_factory=list)


class Orchestrator:
    def __init__(self, registry: List[SubAgentDef]):
        self.registry = registry
        self.parent = Agent("parent", "You are the coordinating lead agent.")
        self.spawned: Dict[str, Agent] = {}
        self._counter = itertools.count()

    # ---- routing: match the prompt against each sub-agent's description
    def route(self, prompt: str) -> SubAgentDef:
        def overlap(d: SubAgentDef) -> int:
            words = set(prompt.lower().split())
            return len(words & set(d.description.lower().replace(",", " ").split()))
        best = max(self.registry, key=overlap)
        self.parent.observe(f"ROUTING: '{prompt[:50]}...' -> {best.name}")
        return best

    def invoke(self, prompt: str) -> str:
        d = self.route(prompt)
        sub = Agent(d.name, d.system_prompt, d.tools, model=MockModel())
        self.spawned[f"{d.name}#{next(self._counter)}"] = sub
        result = sub.run(prompt)          # exploration happens in sub's context
        self.parent.observe(result)       # ONLY the distilled result comes back
        return result

    def fan_out(self, prompts: List[str]) -> List[str]:
        """Embarrassingly parallel research: independent questions, no cross-talk."""
        with ThreadPoolExecutor(max_workers=len(prompts)) as pool:
            return list(pool.map(self.invoke, prompts))


REGISTRY = [
    SubAgentDef(
        "security-reviewer",
        "security vulnerabilities, injection, authentication, secrets, unsafe deserialization",
        "You are a security review specialist. Report only confirmed issues.",
        tools=["read_file", "grep"],
    ),
    SubAgentDef(
        "performance-optimizer",
        "latency, bottleneck, profiling, slow queries, memory, throughput",
        "You are a performance analysis specialist. Report only measured hotspots.",
        tools=["read_file", "profiler"],
    ),
    SubAgentDef(
        "docs-researcher",
        "documentation, research, summarize, compare libraries, background reading",
        "You are a research specialist. Return distilled findings only.",
        tools=["web_search", "read_file"],
    ),
]


def demo() -> None:
    orch = Orchestrator(REGISTRY)

    print("--- routing demo: the description field decides who runs ---")
    for prompt in (
        "audit the upload endpoint for security vulnerabilities and injection risks",
        "find the latency bottleneck behind the slow queries on the search page",
    ):
        result = orch.invoke(prompt)
        print(f"  {result}")

    print("\n--- fan-out demo: three independent research streams in parallel ---")
    results = orch.fan_out([
        "research how competitor A prices its API documentation tiers",
        "research how competitor B handles rate limit documentation",
        "research common billing model comparison summarize approaches",
    ])
    for r in results:
        print(f"  parent received: {r}")

    hidden = sum(a.context_chars() for a in orch.spawned.values())
    kept = orch.parent.context_chars()
    print(f"\ncontext economics: {hidden:,} chars of exploration stayed inside "
          f"sub-agents; only {kept:,} chars ever entered the parent "
          f"({hidden / max(kept, 1):.1f}x compression)")


if __name__ == "__main__":
    demo()
