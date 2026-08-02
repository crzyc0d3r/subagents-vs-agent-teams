# subagents-vs-agent-teams

Most people reach for multi-agent systems the moment a task feels complex —
almost always the wrong instinct. The right question is not "should I use
multiple agents?" but "**what kind of coordination does this task actually
need?**" Modern agent stacks (e.g. [Claude's sub-agents](https://docs.claude.com/en/docs/claude-code/sub-agents))
offer two distinct paradigms that look similar and solve completely different
problems. This repo implements both over a tiny deterministic mock-LLM
runtime so you can *run* the difference, watch the message traffic, and
measure the context economics.

```mermaid
flowchart TB
    subgraph SA[Sub-agents: parallelism through isolation]
        P[parent / coordinator] -->|task| S1[security-reviewer<br/>own context]
        P -->|task| S2[performance-optimizer<br/>own context]
        P -->|task| S3[docs-researcher<br/>own context]
        S1 -.->|distilled result only| P
        S2 -.->|distilled result only| P
        S3 -.->|distilled result only| P
    end
    subgraph AT[Agent teams: coordination through communication]
        L[team lead] --> TL[(shared task list<br/>pending / in_progress / done<br/>+ blocked_by deps)]
        B[backend agent] <--> TL
        F[frontend agent] <--> TL
        F <-->|peer-to-peer messages| B
    end
```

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
| `runtime.py` | Mock runtime: deterministic `MockModel`, `Agent` with an isolated context window, per-agent context accounting. |
| `subagents.py` | The sub-agent paradigm: `SubAgentDef` registry, description-based routing, parallel fan-out, results-only return, compression metrics. |
| `teams.py` | The team paradigm: `SharedTaskList` with `blocked_by`, peer-to-peer `MessageBus`, persistent `Teammate`s, `TeamLead` plan/synthesize. |
| `patterns.py` | The five orchestration patterns as minimal functions: chaining, routing, parallelization (voting + sectioning), orchestrator-worker, evaluator-optimizer. |
| `compare.py` | Runs everything and prints the decision rules. |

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
