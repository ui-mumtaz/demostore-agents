"""Simple version: a small classifier, trained on old reviews that people have checked. No language model, no cost."""
import sys
from functools import cache
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

OLD = [line.split("\t") for line in Path(__file__).with_name("old_reviews.tsv").read_text("utf-8").splitlines()]


@cache
def train(changed=False):
    """Column one is the broken line of the policy, 0 means fine. changed: people have checked line 4 again."""
    blocked = [line != "0" and (line != "4" or changed) for line, _ in OLD]
    model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                          LogisticRegression(alpha=0.05, class_weight="balanced"))
    return model.fit([text for _, text in OLD], blocked)


def check(review, retrained=False):
    """Return True if we may publish the review."""
    return not train(retrained).predict([review])[0]


if __name__ == "__main__":
    print("publish" if check(sys.argv[1], "--retrain" in sys.argv) else "block")
