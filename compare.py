"""Run both paradigms side by side, then the five orchestration patterns."""
from __future__ import annotations

import patterns
import subagents
import teams

RULES = """
choosing between them
---------------------
sub-agents  : fire-and-forget. Embarrassingly parallel work - independent
              research streams, codebase exploration, lookups where the parent
              only needs the summary. No peer talk, no shared state, dies with
              the session. Value = context compression + isolation.
agent teams : ongoing coordination. Work that needs negotiation - outputs
              reconciled before proceeding, discoveries in one thread changing
              another. Peers message directly; shared task list + blocked_by
              handles sequencing. Value = communication + persistence.

design from first principles: split by CONTEXT, not by role. If two subtasks
need deeply overlapping information they belong in ONE agent (the agent that
implements a feature should write its tests). Start with a single agent, push
it until it breaks; the failure point tells you what to add next.
"""


def main() -> None:
    print("=" * 70)
    print("PARADIGM 1: SUB-AGENTS (parallelism through isolation)")
    print("=" * 70)
    subagents.demo()

    print()
    print("=" * 70)
    print("PARADIGM 2: AGENT TEAMS (coordination through communication)")
    print("=" * 70)
    teams.demo()

    print()
    print("=" * 70)
    print("THE FIVE ORCHESTRATION PATTERNS")
    print("=" * 70)
    patterns.demo()

    print(RULES)


if __name__ == "__main__":
    main()
