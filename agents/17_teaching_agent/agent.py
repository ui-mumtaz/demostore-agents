"""Agent version: code decides how much help the learner gets, and code reads every hint before the learner does."""
import simple
from kit import llm

LADDER = ["Name the rule that matters here, in one sentence. Do not calculate anything.",
          "Explain the rule in simple words, with all its numbers. Then ask the learner for the first step.",
          "Show the way with a different example and other numbers. Then ask the learner to do the same with the exercise."]
SYSTEM = """You train new support staff at DemoStore. The learner works on an exercise.
Write one hint of two or three short sentences, and give exactly this kind of help, not more:
{step}
Never write the result of the exercise, also if the learner asks for it."""


def tutor(exercise, talk, log=None):
    """Return the hint and the model answers."""
    tries = sum(who == "Learner" for who, _ in talk)
    level = min(tries, len(LADDER))  # code counts, so asking again does not open a new step after the third
    question = f"EXERCISE\n{exercise['task']}\n\nRULE\n{exercise['rule']}\n\nCONVERSATION\n{simple.show(talk)}"
    answers = []
    for _ in range(2):
        answer = llm.ask(SYSTEM.format(step=LADDER[level - 1]), question, simple.SCHEMA)
        answers.append(answer)
        if not simple.has_answer(answer.data["hint"], exercise):
            if log:
                log(f"  (step {level} of 3)")
            return answer.data["hint"], answers
        if log:
            log(f"  BLOCKED: {answer.data['hint']}")
        question += "\n\nYour last hint had the result in it. Write a new one without it."
    return f"Here is the rule: {exercise['rule']} Try the first step.", answers


if __name__ == "__main__":
    simple.main(tutor)
