"""The four teams of DemoStore: what each one may do, and when."""
TODAY = "2026-11-30"
TEAMS = {
    "delivery": """- change_address: the customer wants another address, and the status is open or packed.
- send_to_shop: the customer wants another address, but the status is shipped. The parcel then goes to a parcel shop.
- ask_to_wait: the status is shipped, the customer misses the parcel, and today is less than 3 days after the promised date.
- start_search: the status is shipped, and today is 3 or more days after the promised date. Or the status is delivered,
  the customer has nothing, and the neighbours have nothing either.
- check_neighbours: the status is delivered, but the customer has nothing and did not ask the neighbours yet.""",
    "returns": """- cancel: the customer does not want the goods any more, and the status is open or packed.
- refuse_at_door: the customer does not want the goods any more, but the status is shipped.
- return_label: the customer wants to give the goods back, and they were delivered 30 days ago or less.
- too_late: the customer wants to give the goods back, but they were delivered more than 30 days ago.
- refund: the status is returned, and the paid amount is 200 euros or less.
- ask_manager: the status is returned, and the paid amount is more than 200 euros.""",
    "technical": """- stop_use: something smells burnt, smokes, or gets much too hot. This comes before everything else.
- send_guide: the product does not work, and the customer did not get the guide yet.
- book_repair: the guide did not help, and the goods were delivered 24 months ago or less.
- paid_repair: the guide did not help, and the goods were delivered more than 24 months ago.""",
    "billing": """- send_invoice: the customer needs a copy of the invoice.
- correct_invoice: a name or an address on the invoice is wrong, and the invoice is 14 days old or less.
- new_invoice: a name or an address on the invoice is wrong, and the invoice is more than 14 days old.
- cancel_fee: the customer got a reminder fee, but had paid before the date of the reminder.
- keep_fee: the customer got a reminder fee, and had not paid before the date of the reminder.""",
}
ACTIONS = {team: [line[2:].split(":")[0] for line in text.splitlines() if line.startswith("- ")] for team, text in TEAMS.items()}


def show(orders):
    return "\n".join(", ".join(f"{name}: {value}" for name, value in order.items()) for order in orders)


def schema(actions):
    return {
        "type": "object",
        "properties": {"action": {"type": "string", "enum": actions}, "order": {"type": "string"}, "reply": {"type": "string"}},
        "required": ["action", "order", "reply"],
        "additionalProperties": False,
    }
