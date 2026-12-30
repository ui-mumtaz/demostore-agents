"""The Agent Control Room.

uv run run.py room                 saved answers at their original speed, no key needed
uv run run.py room --live          buy missing answers
uv run run.py room --new           begin with an empty room
uv run run.py room --fast          saved answers without waiting
"""
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from control_room import flow, scoreboard
from kit import budget

SCREEN = Path(__file__).parent / "screen/dist/screen/browser"
PORT = 8030


class NewCase(BaseModel):
    mail: int


class Decision(BaseModel):
    yes: bool


def build(room, screen=SCREEN):
    @asynccontextmanager
    async def life(_):
        room.resume()  # every start of the server continues what was open
        yield

    app = FastAPI(title="Agent Control Room", lifespan=life)

    @app.get("/api/state")
    def state():
        inbox = [{key: mail[key] for key in ("id", "from", "subject", "text")} for mail in flow.INBOX.values()]
        return {"live": os.environ.get("DEMO_LIVE") == "1", "spent": budget.spent(), "inbox": inbox,
                "cases": room.cases(), "payments": room.payments()}

    @app.get("/api/scoreboard")
    def verdicts():
        return flow.json.loads(scoreboard.FILE.read_text("utf-8"))

    @app.post("/api/cases", status_code=201)
    def new_case(new: NewCase):
        if new.mail not in flow.INBOX:
            raise HTTPException(404, "There is no such email.")
        number = room.open(new.mail)
        room.start(number)
        return {"id": number}

    @app.post("/api/cases/{number}/decision")
    def decide(number: int, decision: Decision):
        return {"changed": room.decide(number, decision.yes)}

    if screen.exists():
        app.mount("/", StaticFiles(directory=screen, html=True))
    return app


def main():
    if "--new" in sys.argv:  # only our own three demo files
        for name in ("room.db", "desk.db", "office.db"):
            (flow.WORK / name).unlink(missing_ok=True)
    room = flow.Room(original_speed="--fast" not in sys.argv)
    print(f"Agent Control Room: http://localhost:{PORT}   (stop it with Ctrl+C)", flush=True)
    uvicorn.run(build(room), host="127.0.0.1", port=PORT, log_level="warning")  # only this computer can open it


if __name__ == "__main__":
    main()
