"""Explicit LangGraph policies. Ground truth and reference witnesses never enter state."""

from collections.abc import Callable
from enum import StrEnum
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from .provider import Reply
from .puzzles import Puzzle
from .verification import MAX_ANSWER_CHARS, check_expression


class Method(StrEnum):
    DIRECT = "direct"
    REFLECTION = "reflection"
    TOOL = "tool"
    ITERATIVE = "iterative"
    SEARCH = "search"


LABELS = {
    Method.DIRECT: "Direct LLM",
    Method.REFLECTION: "Self-reflection",
    Method.TOOL: "Verifier tool",
    Method.ITERATIVE: "Iterative graph",
    Method.SEARCH: "Exhaustive search",
}
MAX_ITERATIONS = 4
CALL_LIMITS = {
    Method.DIRECT: 1,
    Method.REFLECTION: 2,
    Method.TOOL: 2,
    Method.ITERATIVE: MAX_ITERATIONS,
    Method.SEARCH: 0,
}
Ask = Callable[[Puzzle, Method, int, str], Reply]


class State(TypedDict):
    digits: Puzzle
    attempts: list[Reply]
    feedback: list[str]
    verified: bool


def initial_state(digits: Puzzle) -> State:
    return {"digits": digits, "attempts": [], "feedback": [], "verified": False}


def build_graph(method: Method, ask: Ask):
    if method == Method.SEARCH:
        raise ValueError("The deterministic search policy runs locally.")

    def propose(state: State):
        prompt = "Digits: " + " ".join(map(str, state["digits"]))
        prior = state["attempts"]
        if prior and method == Method.REFLECTION:
            prompt += (
                f"\nPrevious answer: {prior[-1].answer[:MAX_ANSWER_CHARS]!r}."
                "\nReview the digit counts and arithmetic yourself. Keep or revise the answer."
            )
        elif prior:
            for n, (reply, feedback) in enumerate(zip(prior, state["feedback"], strict=True), 1):
                prompt += (
                    f"\nAttempt {n}: {reply.answer[:MAX_ANSWER_CHARS]!r}\nVerifier: {feedback}"
                )
            prompt += (
                "\nUse the verifier feedback. Keep a verified answer or try a different expression."
            )
        reply = ask(state["digits"], method, len(prior) + 1, prompt)
        return {"attempts": [*prior, reply]}

    def verify(state: State):
        reply = state["attempts"][-1]
        if reply.status != "completed":
            verified, feedback = False, f"The last response had status {reply.status}."
        else:
            check = check_expression(state["digits"], reply.answer)
            verified, feedback = check.code == "valid", check.feedback
        return {"feedback": [*state["feedback"], feedback], "verified": verified}

    graph = StateGraph(State)
    graph.add_node("draft", propose)
    graph.add_edge(START, "draft")
    if method == Method.DIRECT:
        graph.add_edge("draft", END)
    elif method == Method.REFLECTION:
        graph.add_node("review", propose)
        graph.add_edge("draft", "review")
        graph.add_edge("review", END)
    else:
        graph.add_node("verify", verify)
        graph.add_node("revise", propose)
        graph.add_edge("draft", "verify")
        if method == Method.TOOL:
            graph.add_edge("verify", "revise")
            graph.add_edge("revise", END)
        else:

            def route(state: State) -> str:
                if state["verified"] or len(state["attempts"]) >= MAX_ITERATIONS:
                    return "finish"
                return "retry"

            graph.add_conditional_edges("verify", route, {"finish": END, "retry": "revise"})
            graph.add_edge("revise", "verify")
    return graph.compile()
