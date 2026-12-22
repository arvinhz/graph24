import pytest

from graph24.provider import Reply
from graph24.workflows import MAX_ITERATIONS, Method, build_graph, initial_state

DIGITS = (1, 2, 3, 4)


def invoke(method, answers):
    prompts = []

    def ask(digits, policy, index, prompt):
        assert (digits, policy, index) == (DIGITS, method, len(prompts) + 1)
        prompts.append(prompt)
        return Reply(answers[index - 1], "completed", "fixture", 10, 0, 4, 0.02)

    state = build_graph(method, ask).invoke(initial_state(DIGITS))
    return state, prompts


def test_same_initial_prompt_and_distinct_feedback():
    answers = ["IMPOSSIBLE", "1*2*3*4"]
    direct, direct_prompts = invoke(Method.DIRECT, answers)
    reflection, review_prompts = invoke(Method.REFLECTION, answers)
    tool, tool_prompts = invoke(Method.TOOL, answers)
    iterative, loop_prompts = invoke(Method.ITERATIVE, answers)
    assert direct_prompts[0] == review_prompts[0] == tool_prompts[0] == loop_prompts[0]
    assert direct["attempts"][0].answer == answers[0]
    assert reflection["feedback"] == []
    assert "Verifier:" not in review_prompts[1]
    assert "This claim is unverified" in tool_prompts[1]
    assert tool_prompts[1] == loop_prompts[1]
    assert len(tool["feedback"]) == 1
    assert iterative["verified"] and len(iterative["attempts"]) == 2


@pytest.mark.parametrize(
    ("method", "answers", "count"),
    [
        (Method.DIRECT, ["IMPOSSIBLE"], 1),
        (Method.REFLECTION, ["1*2*3*4", "IMPOSSIBLE"], 2),
        (Method.TOOL, ["1*2*3*4", "1*2*3*4"], 2),
        (Method.ITERATIVE, ["1*2*3*4"], 1),
        (Method.ITERATIVE, ["IMPOSSIBLE"] * MAX_ITERATIONS, MAX_ITERATIONS),
    ],
)
def test_termination(method, answers, count):
    state, prompts = invoke(method, answers)
    assert len(state["attempts"]) == len(prompts) == count
