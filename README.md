# Subagents and agent teams

Compare [subagents](https://docs.claude.com/en/docs/claude-code/sub-agents) and agent teams on a deterministic mock runtime. Follow the messages each agent receives and measure how much context the two coordination patterns consume.

![Subagents and agent teams · Architecture and data flow](docs/architecture.svg)

**Sub-agents** are fire-and-forget contractors: own system prompt, own tools,
clean isolated context, one job. Only the final result returns to the parent —
never the reasoning chain. The payoff is *compression* (exploration stays out
of the parent's context) plus predictability: sub-agents cannot spawn
sub-agents and cannot talk to each other. The `description` field is the
routing signal — a prompt about "security vulnerabilities" lands on the
security reviewer, a latency question on the performance optimizer.

**Agent teams** are long-running colleagues: they persist, accumulate
context, claim work off a shared task list with `blocked_by` dependencies,
and message each other *directly* — a frontend agent can tell the backend
"the API response structure needs to change" without the lead mediating.

## Code map

| File | Responsibility |
| --- | --- |
| [`runtime.py`](runtime.py) | Mock runtime: deterministic `MockModel`, `Agent` with an isolated context window, per-agent context accounting. |
| [`subagents.py`](subagents.py) | The sub-agent paradigm: `SubAgentDef` registry, description-based routing, parallel fan-out, results-only return, compression metrics. |
| [`teams.py`](teams.py) | The team paradigm: `SharedTaskList` with `blocked_by`, peer-to-peer `MessageBus`, persistent `Teammate`s, `TeamLead` plan/synthesize. |
| [`patterns.py`](patterns.py) | The five orchestration patterns as minimal functions: chaining, routing, parallelization (voting + sectioning), orchestrator-worker, evaluator-optimizer. |
| [`compare.py`](compare.py) | Runs everything and prints the decision rules. |

## Run it

```bash
python compare.py     # no dependencies; each module also runs standalone
```

The sub-agent demo prints the routing decisions, the fan-out results, and a
context-economics line (typically ~4-6x compression: thousands of exploration
chars stay inside workers, a few hundred reach the parent). The team demo
prints the scheduler rounds (watch `backend-tests` stay pending until
`backend-api` is done), the peer messages the lead never saw, and per-agent
context growth.

## Choosing (the short version)

Use **sub-agents** for embarrassingly parallel work: independent research
streams, codebase exploration, lookups where the parent only needs the
summary. Use **agent teams** when the work needs ongoing negotiation:
outputs reconciled before proceeding, or a discovery in one workstream
changing another. And often use **neither**: elaborate pipelines are
regularly matched by better prompting on a single agent. Split by *context*,
not by role — if two subtasks need deeply overlapping information they belong
to the same agent (the agent that implements a feature should also write its
tests). Start with a single agent, push it until it breaks, and let the
failure point tell you what to add.

Known failure modes to design against: vague task descriptions (duplicated
work), verification agents that declare victory without verifying (make the
checks concrete), and compounding token costs (tier your models; keep the
capable one only where it matters).
