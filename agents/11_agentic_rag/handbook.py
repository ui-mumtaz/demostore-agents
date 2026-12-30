"""The 40 policy pages of DemoStore, and a simple search over them."""
import re
import sys
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer

PAGES = {}
for block in re.split(r"\n(?=P-\d\d )", Path(__file__).with_name("pages.txt").read_text("utf-8").strip()):
    title, _, body = block.partition("\n")
    PAGES[title[:4]] = f"{title}\n{body}"

CONTENTS = "\n".join(page.split("\n")[0] for page in PAGES.values())  # the titles of all 40 pages

if "--remove" in sys.argv:  # for the break: take pages out of the handbook
    for number in sys.argv[sys.argv.index("--remove") + 1].split(","):
        del PAGES[number]

_words = TfidfVectorizer(sublinear_tf=True, stop_words="english")
_index = _words.fit_transform(PAGES.values())


def search(text, count=3):
    """The pages that share the most important words with the text. No model needed."""
    points = (_index @ _words.transform([text]).T).toarray().ravel()
    names = list(PAGES)
    best = sorted(range(len(names)), key=lambda place: -points[place])[:count]
    return [names[place] for place in best if points[place] > 0]


def text(numbers):
    return "\n\n".join(PAGES[number] for number in numbers)
