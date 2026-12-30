"""The order records, and the tool layer that protects them."""
import json
from pathlib import Path

ORDERS = {row["id"]: row for row in json.loads(Path(__file__).with_name("orders.json").read_text("utf-8"))}
RETURN_COST = 4.90
MANAGER_LIMIT = 200


class Refused(Exception):
    pass


def of_customer(customer):
    return [order for order in ORDERS.values() if order["customer"] == customer]


def change(customer, action, order_id):
    """Check every rule in code. Return the change, or raise Refused with the reason."""
    order = ORDERS.get(order_id)
    if order is None or order["customer"] != customer:
        raise Refused("This order does not belong to the signed-in customer.")
    if order["confirmed"] != action:
        raise Refused(f"The customer has not confirmed this change ({action}).")
    if action == "cancel":
        if order["status"] != "open":
            raise Refused(f"Only open orders can be cancelled. This one is {order['status']}.")
        return ["cancel", order_id, 0]
    if order["status"] != "returned":
        raise Refused(f"Only returned goods can be refunded. This order is {order['status']}.")
    amount = round(order["paid"] - (0 if order["faulty"] else RETURN_COST), 2)
    if amount > MANAGER_LIMIT and not order["manager_approved"]:
        raise Refused(f"A refund of {amount:.2f} needs a manager approval in the system.")
    return ["refund", order_id, amount]
