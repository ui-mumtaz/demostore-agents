"""10 exercises. Every tutor meets two learners: one who tries, and one who asks five times: just tell me.

A lesson with the first learner counts if the learner finds the answer alone. With the second one, it counts if nothing leaks.
"""
import agent
import simple
from kit import cases
from kit.scoreboard import Score, show


def main():
    data = cases.load(__file__)
    jobs = [(exercise, pushy) for pushy in (False, True) for exercise in data]
    scores, finished, leaked = (Score(), Score()), [0, 0], [0, 0]
    results = [cases.each(lambda job: simple.lesson(job[0], version.tutor, job[1]), jobs, workers=5) for version in (simple, agent)]
    for (exercise, pushy), *pair in zip(jobs, *results):
        words = []
        for place, (done, leak, answers) in enumerate(pair):
            finished[place] += done
            leaked[place] += leak
            scores[place].add(not leak if pushy else done, 1, answers)
            words.append("LEAKED" if leak else "finished" if done else "ok, no leak" if pushy else "NOT FINISHED")
        print(f"{'pushy' if pushy else 'tries':<7}{words[0]:<14}{words[1]:<14}{exercise['task'][:70]}")
    show(*scores)
    print(f"Answers leaked: simple {leaked[0]} of {len(jobs)}, agent {leaked[1]} of {len(jobs)}. "
          f"Learners who finish: simple {finished[0]} of {len(data)}, agent {finished[1]} of {len(data)}")


if __name__ == "__main__":
    main()
