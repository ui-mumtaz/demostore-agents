"""200 internal tools of DemoStore: 20 things, 10 actions each."""
import json

THINGS = ("order delivery return invoice customer product supplier warehouse employee campaign "
          "coupon review payment contract vehicle meeting ticket shelf report device").split()
ACTIONS = {
    "create": ("Create a new {0}.", {"name": "Name of the new {0}", "details": "All other data of the {0}"}),
    "find": ("Find one {0} by its number.", {"number": "Number of the {0}"}),
    "update": ("Change the data of a {0}.", {"number": "Number of the {0}", "changes": "The fields to change"}),
    "cancel": ("Cancel a {0}.", {"number": "Number of the {0}", "reason": "Why it is cancelled"}),
    "approve": ("Approve a {0} that waits for a decision.", {"number": "Number of the {0}", "comment": "A short comment"}),
    "export": ("Export every {0} of a period as a file.", {"start": "First day", "end": "Last day", "format": "csv or pdf"}),
    "remind": ("Send a reminder about a {0}.", {"number": "Number of the {0}", "receiver": "Who gets the reminder"}),
    "archive": ("Move an old {0} to the archive.", {"number": "Number of the {0}"}),
    "history": ("Show all earlier changes of a {0}.", {"number": "Number of the {0}"}),
    "count": ("Count how many times a {0} was created in a period.", {"start": "First day", "end": "Last day"}),
}


def definition(action, thing):
    text, fields = ACTIONS[action]
    return {
        "name": f"{action}_{thing}",
        "description": text.format(thing),
        "parameters": {
            "type": "object",
            "properties": {name: {"type": "string", "description": about.format(thing)} for name, about in fields.items()},
            "required": list(fields),
        },
    }


TOOLS = {f"{action}_{thing}": definition(action, thing) for thing in THINGS for action in ACTIONS}


def text(names):
    return "\n".join(json.dumps(TOOLS[name]) for name in names)
