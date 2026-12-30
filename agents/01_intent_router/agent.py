"""Agent version: a small classifier takes the clear messages, the model takes the rest."""
import re
import sys
from functools import cache
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict
from sklearn.pipeline import make_pipeline

import simple

DATA = Path(__file__).parents[2] / "data"
WANTED = 0.95  # the classifier may decide alone only where it is right 95 times in 100
QUESTION = "Can you tell us a little more? Is it about an order, a delivery, a return, a payment, your account or a product?"


def build():
    words = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    return make_pipeline(words, LogisticRegression(alpha=0.1, max_iter=1000))


def load_training(fixed=True):
    files = ["router_training.tsv"] + (["router_unclear.tsv"] if fixed else [])
    lines = [line for name in files for line in (DATA / name).read_text("utf-8").splitlines()]
    rows = [line.split("\t") for line in lines]
    return [text for _, text in rows], [team for team, _ in rows]


@cache
def train(fixed=True):
    """Train the classifier and choose its limit. The test messages are never used here."""
    texts, teams = load_training(fixed)
    model = build().fit(texts, teams)
    # Each training message is judged by a model that did not see it.
    tested = cross_val_predict(build(), texts, teams, cv=5, method="predict_proba")
    results = [(row.max(), model.classes_[row.argmax()] == team)
               for row, team in zip(tested, teams) if model.classes_[row.argmax()] != "unclear"]
    return model, choose_limit(results)


def choose_limit(results):
    """The lowest limit where the messages above it are right often enough."""
    for limit in sorted(sure for sure, _ in results):
        above = [right for sure, right in results if sure >= limit]
        if sum(above) / len(above) >= WANTED:
            return float(limit)
    return 1.01  # never sure: every message goes to the model


def split(message):
    """Cut a message into its sentences, and at "and", "also" and "but"."""
    parts = re.split(r"[.!?]\s+|,?\s+(?:and|also|but)\s+", message)
    return [part for part in parts if part.strip()]


def classify(message, fixed=True):
    model, _ = train(fixed)
    chances = model.predict_proba([message])[0]
    return str(model.classes_[chances.argmax()]), float(chances.max())


def route(message, limit=None, fixed=True):
    """Return the teams, the model answer (None if no call was needed) and how sure we were."""
    limit = train(fixed)[1] if limit is None else limit
    # The fix: every part must be clear, and every part must need the same team.
    parts = [message, *split(message)] if fixed else [message]
    votes = [classify(part, fixed) for part in parts]
    teams = {team for team, _ in votes}
    sure = min(chance for _, chance in votes)
    if sure >= limit and len(teams) == 1 and "unclear" not in teams:
        return sorted(teams), None, sure
    chosen, answer = simple.route(message)
    return chosen, answer, sure


if __name__ == "__main__":
    teams, answer, sure = route(sys.argv[1])
    print(f"Classifier: {sure:.2f} sure, limit {train()[1]:.2f}")
    print("Decided by:", "the model" if answer else "the classifier, no model call")
    print("Teams:", ", ".join(teams) or f"none. {QUESTION}")
