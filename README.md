# DemoStore Agents

30 small AI agents for DemoStore, a fictional online store. Each one is tested against a simpler version.
All customers, orders and emails are invented. Agent 30 uses public security notices, see `agents/30_scheduled_watch/SOURCE.md`.

## Start (no key needed)

Install [uv](https://docs.astral.sh/uv/), then:

```
uv sync
uv run run.py 1
```

Every answer that we bought is saved in the folder `replay`, so all tests run without a key and without cost.

| Command | What it does |
|---|---|
| `uv run run.py 6` | test agent 6 against its simple version |
| `uv run run.py 6 agent 3` | show one case |
| `uv run run.py scoreboard` | all 30 verdicts |
| `uv run run.py room` | the Agent Control Room: one email, eight agents |
| `uv run run.py room test` | the connected system against one prompt |
| `uv run pytest` | all tests, without network |

New answers need a key: copy `.env.example` to `.env`, add your key, and use `--live`. All paid calls stop at 10 dollars (`settings.py`).

Agents 9 and 21 to 24 run code that a model wrote. They need Docker, and the code has no network. Agent 25 needs Google Chrome.
The Control Room screen needs Node.js once: `cd control_room/screen`, `npm install`, `npm run build`.

## Good to know

- Results come from GPT-6 Luna, December 2026, one run each. Other models give other results.
- These are examples for learning. Test much more before you use them in a real business.
- The idea to test 30 agent patterns against simpler versions comes from Fareed Khan,
  [30 AI Agents Every AI Engineer Must Build](https://levelup.gitconnected.com/30-ai-agents-every-ai-engineer-must-build-ad3c4eff6407).
  Code, data and examples here are our own.
- One exception: `agents/30_scheduled_watch/notices.jsonl` is a shortened copy of notices from the
  [GitHub Advisory Database](https://github.com/github/advisory-database), licence CC-BY 4.0, read on 30 December 2026.

## Licence

The code is under the [MIT licence](LICENSE): you may use, change and share it, if you keep the licence text.
The notices in `agents/30_scheduled_watch/notices.jsonl` are not ours and stay under CC-BY 4.0.
