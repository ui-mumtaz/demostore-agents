"""30 products: 10 easy, 20 hard. Correct means: the right tax category.

--hard     12 even harder products
--first    the agent before the fix: the cheap model decides itself if it needs help
--clear    the simple version may think longer
--strong   the simple version is the strong model for every product
"""
import sys

import agent
import settings
import simple
from kit import cases
from kit.scoreboard import Score, show


def main():
    data = cases.load(__file__, "products_hard.jsonl" if "--hard" in sys.argv else None)
    model = settings.ADVISOR_MODEL if "--strong" in sys.argv else None
    effort = "medium" if "--clear" in sys.argv else "low"
    ones = cases.each(lambda case: simple.choose(case["product"], effort, model), data)
    twos = cases.each(lambda case: agent.solve(case["product"], first="--first" in sys.argv), data)
    scores, asked, needed = (Score(), Score()), {"easy": 0, "hard": 0}, 0
    for number, (case, one, (category, answers)) in enumerate(zip(data, ones, twos), 1):
        good = [one.data["category"] == case["category"], category == case["category"]]
        scores[0].add(good[0], 1, [one])
        scores[1].add(good[1], 1, answers)
        advice = answers[-1].model == settings.ADVISOR_MODEL
        asked[case["level"]] += advice
        needed += advice and answers[0].data["category"] != case["category"]
        words = [text if okay else f"WRONG {text}" for text, okay in zip((one.data["category"], category), good)]
        print(f"{number:>2}  {words[0]:<9}{words[1]:<9}{'advice  ' if advice else '        '}{case['level']}  {case['product'][:80]}")
    show(*scores)
    print(f"Advice bought: {asked['easy']} for easy products, {asked['hard']} for hard ones. "
          f"In {needed} of these calls the cheap answer was wrong.")


if __name__ == "__main__":
    main()
