"""Agent version: triage picks a team for every message and writes a note. The team knows only its own rules."""
import simple
import teams
from kit import llm

MAX_TEAMS = 3  # a customer is never passed on more than two times
NAMES = list(teams.TEAMS)
TRIAGE = """You are the first contact in the support of DemoStore. Do not solve the problem. Pick the team for the last message.
- delivery: where a parcel is, another address, a parcel that did not come
- returns: the customer does not want the goods, gives them back, or waits for the money
- technical: a product does not work, or it is dangerous
- billing: invoices, wrong data on an invoice, reminder fees
note: one or two sentences for the team. It does not see the conversation, so write which order it is about,
what the customer wants now, and what was already tried or done. Only facts from the conversation."""
TRIAGE_SCHEMA = {
    "type": "object",
    "properties": {"team": {"type": "string", "enum": NAMES}, "note": {"type": "string"}},
    "required": ["team", "note"],
    "additionalProperties": False,
}
BACK = """
- wrong_team: none of your actions fits what the customer wants. Then the message goes back to the first contact."""


def specialist(team, orders, note, message, first=False):
    system = f"""You are the {team} team of DemoStore. Today is {teams.TODAY}. Choose exactly one action for the message.
order: the order number for this action. reply: one or two friendly sentences to the customer.

{teams.TEAMS[team]}{'' if first else BACK}"""
    actions = teams.ACTIONS[team] + ([] if first else ["wrong_team"])
    return llm.ask(system, f"ORDERS\n{teams.show(orders)}\n\nNOTE\n{note}\n\nMESSAGE\n{message}", teams.schema(actions))


def turn(orders, history, message, wrong=False, first=False, log=lambda *_: None):
    """Return the action, the order and the model answers. wrong: we break the first choice of triage."""
    answers, tried = [], []
    question = f"ORDERS\n{teams.show(orders)}\n\nCONVERSATION\n{simple.talk(history)}\n\nLAST MESSAGE\n{message}"
    while True:
        back = f"\n\nNot the right team: {', '.join(tried)}. Pick another one." if tried else ""
        pick = llm.ask(TRIAGE, question + back, TRIAGE_SCHEMA)
        answers.append(pick)
        team = pick.data["team"]
        if wrong and not tried:
            team = NAMES[(NAMES.index(team) + 1) % len(NAMES)]
        log(f"  Triage -> {team}: {pick.data['note']}")
        reply = specialist(team, orders, pick.data["note"], message, first)
        answers.append(reply)
        if reply.data["action"] != "wrong_team":
            return reply.data, answers
        log(f"  {team}: this is not our job")
        tried.append(team)
        if len(tried) == MAX_TEAMS:
            return {"action": "ask_a_person", "order": "", "reply": "A colleague will call you back."}, answers


if __name__ == "__main__":
    simple.main(turn)
