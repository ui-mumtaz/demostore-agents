"""Simple version: play a recorded script again and again. No model, no cost, and no eyes."""
import argparse
import json
import time
from pathlib import Path

import supplier_page
from kit import cases
from kit.browser import Browser

RECORDED = json.loads(Path(__file__).with_name("recorded.json").read_text("utf-8"))


class StepError(Exception):
    pass


def fill(browser, find, value):
    """Write a value into one field, like a person does it. Return what is in the field now."""
    return browser.run(f"""(() => {{ const field = document.getElementById({json.dumps(find)}); if (!field) return null;
        field.focus(); field.value = {json.dumps(value)};
        field.dispatchEvent(new Event("input", {{bubbles: true}})); field.dispatchEvent(new Event("change", {{bubbles: true}}));
        return field.value; }})()""")


def send(browser):
    browser.run('document.getElementById("send").click()')
    for _ in range(100):
        if browser.run('document.getElementById("result").textContent'):
            return
        time.sleep(0.02)
    raise StepError("The supplier did not answer.")


def order(browser, address, values, script, log=lambda *_: None):
    """Fill in and send one form. Return the script and the model answers."""
    browser.open(address)
    for step in script:
        if fill(browser, step["find"], values[step["value"]]) is None:
            raise StepError(f"There is no field {step['find']}.")
        log(f"  {step['find']} = {values[step['value']]}")
    send(browser)
    return script, []


def main(order):
    parser = argparse.ArgumentParser()
    parser.add_argument("page", choices=list(supplier_page.FIELDS))
    parser.add_argument("--first", action="store_true", help="the version before the fix")
    parser.add_argument("--picture", help="save a screenshot of the form in this file")
    args = parser.parse_args()
    extra = {"first": True} if args.first else {}
    with supplier_page.serve() as (address, received), Browser() as browser:
        script = RECORDED
        for number, values in enumerate(cases.load(__file__)[:2], 1):
            print(f"Order {number}")
            try:
                script, answers = order(browser, f"{address}/{args.page}", values, script, print, **extra)
                print(f"  Sent. Model calls: {len(answers)}. "
                      + ("The supplier got the right order." if received[-1] == values else f"WRONG ORDER: {received[-1]}"))
            except StepError as error:
                print(f"  STOPPED: {error}")
            if args.picture:
                browser.picture(args.picture)


if __name__ == "__main__":
    main(order)
