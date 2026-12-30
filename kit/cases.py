"""Load test cases and run them, a few at the same time."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


DATA = Path(__file__).parent.parent / "data"


def load(script, extra=None):
    """Read data.jsonl from the folder of the script, or an extra set from the data folder."""
    file = DATA / extra if extra else Path(script).with_name("data.jsonl")
    with file.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def each(work, items, workers=6):
    """Run work(item) for every item and keep the order of the results."""
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(work, items))
