"""The five orchestration patterns worth knowing, each as a minimal function.

1. Prompt chaining - sequential steps, each call consumes the previous output.
2. Routing - a classifier sends easy work to cheap models, hard work to
   capable ones; how costs are kept from exploding.
3. Parallelization - voting (same task N times) and sectioning (split work).
4. Orchestrator-worker - decompose, delegate, synthesize; the dominant
   production architecture.
5. Evaluator-optimizer - generate/critique loop for when quality beats speed.
"""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from typing import List

from runtime import MockModel

M = MockModel()


def prompt_chain(steps: List[str], initial: str) -> str:
    payload = initial
    for step in steps:
        _, payload = M.work(f"Chain stage: {step}.", payload)
    return payload


def route(query: str) -> str:
    # the classifier: cheap heuristic first, capable model only when it looks hard
    hard = len(query.split()) > 6 or any(w in query.lower() for w in ("prove", "design", "why"))
    tier = "capable-model" if hard else "cheap-fast-model"
    _, answer = M.work(f"You are the {tier}.", query)
    return f"({tier}) {answer}"


def parallel_voting(task: str, n: int = 3) -> str:
    labels = ["low", "medium", "high"]
    with ThreadPoolExecutor(n) as pool:
        # same task to every voter; odd voters get a paraphrase, so dissent is possible
        votes = list(pool.map(
            lambda i: M.classify(task if i % 2 == 0 else task + " (rephrased)", labels),
            range(n),
        ))
    winner, count = Counter(votes).most_common(1)[0]
    return f"votes={votes} -> consensus '{winner}' ({count}/{n})"


def parallel_sectioning(sections: List[str]) -> List[str]:
    with ThreadPoolExecutor(len(sections)) as pool:
        return list(pool.map(lambda s: M.work("Section worker.", s)[1], sections))


def orchestrator_worker(goal: str) -> str:
    subtasks = [f"{goal} - part {p}" for p in ("data", "analysis", "writeup")]
    results = parallel_sectioning(subtasks)
    _, synthesis = M.work("Synthesizer.", " ; ".join(results))
    return synthesis


def evaluator_optimizer(task: str, rounds: int = 3) -> str:
    _, draft = M.work("Generator.", task)
    for _ in range(rounds):
        _, critique = M.work("Evaluator. Find one concrete weakness.", draft)
        _, draft = M.work("Generator. Revise per the critique.", f"{draft} || {critique}")
    return draft


def demo() -> None:
    print("1. chaining      :", prompt_chain(["outline", "draft", "edit"], "quarterly report")[:90])
    print("2. routing       :", route("what is 2+2")[:90])
    print("                  ", route("prove the algorithm terminates on all inputs")[:90])
    print("3a. voting       :", parallel_voting("classify this ticket's severity"))
    print("3b. sectioning   :", [r[:40] for r in parallel_sectioning(["intro", "body", "conclusion"])])
    print("4. orch-worker   :", orchestrator_worker("competitor analysis")[:90])
    print("5. eval-optimize :", evaluator_optimizer("landing page copy")[:90])


if __name__ == "__main__":
    demo()
