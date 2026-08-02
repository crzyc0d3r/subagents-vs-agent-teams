"""Agent teams: coordination through communication.

Where sub-agents are short-lived contractors, teammates are long-running
agents that persist, message each other DIRECTLY (peer-to-peer, no lead in
the middle), and coordinate through shared state. Three moving parts:

1. a team lead that creates tasks and synthesizes results,
2. teammates, each with its own context window, working in parallel,
3. a shared task list with statuses and `blocked_by` dependencies.

The demo below shows both signature behaviors: a `blocked_by` dependency
(test-writer waits for the backend task without the lead sequencing anything)
and a mid-task peer message (frontend tells backend the API response shape
must change — the lead never mediates).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from runtime import Agent, context_report


@dataclass
class TeamTask:
    tid: str
    description: str
    status: str = "pending"            # pending | in_progress | done
    blocked_by: List[str] = field(default_factory=list)
    owner: Optional[str] = None
    result: Optional[str] = None


class SharedTaskList:
    def __init__(self, tasks: List[TeamTask]):
        self.tasks = {t.tid: t for t in tasks}

    def claimable(self) -> List[TeamTask]:
        return [
            t for t in self.tasks.values()
            if t.status == "pending"
            and all(self.tasks[b].status == "done" for b in t.blocked_by)
        ]

    def all_done(self) -> bool:
        return all(t.status == "done" for t in self.tasks.values())


class MessageBus:
    """Direct peer-to-peer messaging; the lead is not in the loop."""

    def __init__(self) -> None:
        self.inboxes: Dict[str, List[str]] = {}
        self.log: List[str] = []

    def send(self, sender: str, to: str, text: str) -> None:
        self.inboxes.setdefault(to, []).append(f"from {sender}: {text}")
        self.log.append(f"{sender} -> {to}: {text}")

    def drain(self, name: str) -> List[str]:
        return self.inboxes.pop(name, [])


class Teammate(Agent):
    def __init__(self, name: str, specialty: str, bus: MessageBus):
        super().__init__(name, f"You are the {specialty} specialist on a persistent team.")
        self.bus = bus

    def tick(self, board: SharedTaskList) -> bool:
        """One scheduling step: read peer messages, then claim/execute a task."""
        for msg in self.bus.drain(self.name):
            self.observe(f"PEER MESSAGE {msg}")   # peers change my work directly
        mine = [t for t in board.claimable() if self._suited(t)]
        if not mine:
            return False
        task = mine[0]
        task.status, task.owner = "in_progress", self.name
        # scripted discovery: frontend realizes the API shape must change and
        # tells the backend agent directly - no lead mediation
        if task.tid == "frontend-ui":
            self.bus.send(self.name, "backend",
                          "the API response structure needs to change: include 'total_count'")
        task.result = self.run(task.description)
        task.status = "done"
        return True

    def _suited(self, task: TeamTask) -> bool:
        return task.tid.startswith(self.name) or self.name in task.description.lower()


class TeamLead(Agent):
    def __init__(self) -> None:
        super().__init__("lead", "You are the team lead: assign, unblock, synthesize.")

    def plan(self) -> SharedTaskList:
        tasks = [
            TeamTask("backend-api", "backend: implement the /search endpoint returning paged results"),
            TeamTask("frontend-ui", "frontend: build the results page consuming /search"),
            TeamTask("backend-tests", "backend: write integration tests for /search",
                     blocked_by=["backend-api"]),
        ]
        for t in tasks:
            self.observe(f"CREATED {t.tid} (blocked_by={t.blocked_by or 'none'})")
        return SharedTaskList(tasks)

    def synthesize(self, board: SharedTaskList) -> str:
        parts = [f"{t.tid}: {t.result}" for t in board.tasks.values()]
        summary = "SYNTHESIS: " + " | ".join(parts)
        self.observe(summary)
        return summary


def demo() -> None:
    bus = MessageBus()
    lead = TeamLead()
    board = lead.plan()
    team = [Teammate("backend", "backend engineering", bus),
            Teammate("frontend", "frontend engineering", bus)]

    print("--- scheduler: teammates claim unblocked tasks until the board is done ---")
    for round_no in range(1, 8):
        for mate in team:          # every teammate gets a turn each round
            mate.tick(board)
        state = ", ".join(f"{t.tid}={t.status}" for t in board.tasks.values())
        print(f"  round {round_no}: {state}")
        if board.all_done():
            break

    print("\n--- peer-to-peer traffic (lead never saw these) ---")
    for line in bus.log:
        print(f"  {line}")

    print("\n" + lead.synthesize(board))
    agents = {a.name: a for a in [lead, *team]}
    print("\nper-agent context (persistent, accumulates across tasks):")
    print(context_report(agents))


if __name__ == "__main__":
    demo()
