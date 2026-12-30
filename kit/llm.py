"""One small door to both providers, with replay mode and a budget limit.

Replay (the default): answers come from the replay folder. No key, no cost.
Live (--live): a missing answer is bought once, then saved for replay.
"""
import hashlib
import json
import os
import threading
import time
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

import settings
from kit import budget

ROOT = Path(__file__).parent.parent
REPLAY = ROOT / "replay"
_lock = threading.Lock()
_open_calls = threading.Semaphore(12)  # at most 12 paid calls at the same time


class ReplayMissing(RuntimeError):
    pass


class ModelError(RuntimeError):
    pass


@dataclass
class Answer:
    data: dict
    input_tokens: int
    output_tokens: int
    cost: float
    seconds: float
    model: str
    date: str


def ask(system, user, schema, max_output=settings.MAX_OUTPUT_TOKENS, shared=None, effort=settings.EFFORT,
        unfinished_ok=False, model=None):
    """Ask the model once. The answer is a dictionary that follows the schema.

    shared: a long text at the start that other calls use too. The provider keeps it in its cache.
    unfinished_ok: if the model runs out of its output limit, return data = None and count the cost.
    model: only agent 28 uses this, to ask a stronger model.
    """
    request = {
        "model": model or os.environ.get("DEMO_MODEL", settings.MAIN_MODEL),
        "effort": effort,
        "max_output": max_output,
        "system": system,
        "user": user,
        "schema": schema,
    }
    if shared:
        request["shared"] = shared
    agent = os.environ.get("DEMO_AGENT", "other")
    key = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()

    saved = _read(agent).get(key)
    if saved:
        return Answer(**saved)
    if os.environ.get("DEMO_LIVE") != "1":
        raise ReplayMissing("No saved answer for this request. Add --live to buy it (needs a key).")

    with _open_calls:
        answer = _buy(request, agent, unfinished_ok)
    with _lock:
        with _file(agent).open("a", encoding="utf-8") as file:
            file.write(json.dumps({"key": key, **asdict(answer)}, ensure_ascii=False) + "\n")
    return answer


def _file(agent):
    return REPLAY / f"{agent}.jsonl"


def _read(agent):
    if not _file(agent).exists():
        return {}
    with _lock:
        rows = [json.loads(line) for line in _file(agent).read_text("utf-8").splitlines()]
    return {row.pop("key"): row for row in rows}


def _buy(request, agent, unfinished_ok=False):
    # One token is at least one byte, so the byte count is a safe upper limit.
    # The extra 2,000 covers what the provider adds around the prompt.
    size = len(json.dumps(request, ensure_ascii=False).encode()) + 2000
    # 1.25 because writing to the prompt cache costs up to 25 percent more.
    worst = budget.price(request["model"], size, request["max_output"]) * 1.25
    budget.reserve(worst)
    cost = worst  # if we never learn the real cost, count the worst case
    try:
        start = time.perf_counter()
        send = _send_claude if request["model"].startswith("claude") else _send_openai
        text, problem, tokens = send(request)
        seconds = time.perf_counter() - start
        cost = budget.price(request["model"], **tokens)
    except Exception as error:
        status = getattr(error, "status_code", None) or 0
        if isinstance(error, ModelError) or 400 <= status < 500:
            cost = 0  # refused before the model ran, so nothing was bought
        if status:
            # Never show the provider's own text: it can contain part of the key.
            raise ModelError(f"HTTP {status} {getattr(error, 'code', None) or type(error).__name__}") from None
        raise
    finally:
        budget.settle(worst, cost, agent, request["model"])
    used = tokens["fresh"] + tokens["cache_read"] + tokens["cache_write"]
    if problem and unfinished_ok:
        text = "null"
    elif problem:
        raise ModelError(problem)
    # Once, the model sent two answers in one reply. Only the first one counts.
    data, _ = json.JSONDecoder().raw_decode(text.strip())
    return Answer(data, used, tokens["output"], cost,
                  round(seconds, 3), request["model"], date.today().isoformat())


def _send_openai(request):
    from openai import OpenAI

    # max_retries=0: a hidden second try could be a hidden second bill.
    question, extra = request["user"], {}
    if request.get("shared"):
        # Save the prompt exactly here, after the shared text, and nowhere else.
        mark = {"prompt_cache_breakpoint": {"mode": "explicit"}}
        question = [{"role": "user", "content": [
            {"type": "input_text", "text": request["shared"], **mark},
            {"type": "input_text", "text": request["user"]}]}]
        extra = {"prompt_cache_options": {"mode": "explicit"}}
    client = OpenAI(api_key=_key("OPENAI_API_KEY"), max_retries=0, timeout=settings.TIMEOUT_SECONDS)
    reply = client.responses.create(
        model=request["model"],
        instructions=request["system"],
        input=question,
        reasoning={"effort": request["effort"]},
        max_output_tokens=request["max_output"],
        text={"format": {"type": "json_schema", "name": "answer",
                         "schema": request["schema"], "strict": True}},
        store=False,
        extra_body=extra,
    )
    details = reply.usage.input_tokens_details
    read, write = details.cached_tokens or 0, details.cache_write_tokens or 0
    tokens = {"fresh": reply.usage.input_tokens - read - write, "output": reply.usage.output_tokens,
              "cache_read": read, "cache_write": write}
    done = reply.status == "completed" and reply.output_text
    return reply.output_text, None if done else f"No full answer (status: {reply.status})", tokens


def _send_claude(request):
    from anthropic import Anthropic

    question = request["user"]
    if request.get("shared"):
        question = [{"type": "text", "text": request["shared"], "cache_control": {"type": "ephemeral"}},
                    {"type": "text", "text": request["user"]}]
    client = Anthropic(api_key=_key("ANTHROPIC_API_KEY"), max_retries=0, timeout=settings.TIMEOUT_SECONDS)
    reply = client.messages.create(
        model=request["model"],
        system=request["system"],
        messages=[{"role": "user", "content": question}],
        max_tokens=request["max_output"],
        output_config={"effort": request["effort"],
                       "format": {"type": "json_schema", "schema": request["schema"]}},
    )
    tokens = {"fresh": reply.usage.input_tokens, "output": reply.usage.output_tokens,
              "cache_read": reply.usage.cache_read_input_tokens or 0,
              "cache_write": reply.usage.cache_creation_input_tokens or 0}
    text = next((block.text for block in reply.content if block.type == "text"), "")
    done = reply.stop_reason == "end_turn" and text
    return text, None if done else f"No full answer (stop reason: {reply.stop_reason})", tokens


def _key(name):
    """Read one key from the environment or from .env. Never print it."""
    if os.environ.get(name):
        return os.environ[name]
    env = ROOT / ".env"
    for line in env.read_text("utf-8-sig").splitlines() if env.exists() else []:
        if line.split("=")[0].strip() == name and line.partition("=")[2].strip():
            return line.partition("=")[2].strip().strip("\"'")
    raise ModelError(f"{name} is empty. Paste your key into the .env file.")
