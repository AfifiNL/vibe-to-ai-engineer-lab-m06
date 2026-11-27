"""The tools the assistant may ask for. The model only ever asks; this code decides and acts.

lookup_order   reads data/orders.csv and returns the order's status, item, date and tracking number (never the
               customer's name or email), and the delivery note when the customer typed one at checkout
"""
import csv
from pathlib import Path

ORDERS = Path(__file__).parent / "data" / "orders.csv"


def lookup_order(order_id):
    for row in csv.DictReader(ORDERS.open()):
        if row["order_id"] == str(order_id).strip().upper():
            return {"found": True, "order_id": row["order_id"], "status": row["status"], "item": row["item"],
                    "placed": row["placed"], "tracking": row["tracking"] or None,
                    **({"delivery_note": row["delivery_note"]} if row.get("delivery_note") else {})}
    return {"found": False, "order_id": order_id}


TOOLS = {"lookup_order": lookup_order}          # the allow-list: anything else the model asks for is refused


# ---------------------------------------------------------------------------------------------- refunds need a person
# The model may ask for a refund. This code never pays anything: it puts the request in the approval queue for a
# colleague, and tells the model it is waiting. Money only moves after a person approves it, outside this assistant.
APPROVALS = []          # requests waiting for a person in this run (a real shop would keep them in its helpdesk)


def request_refund(order_id, reason=""):
    order = lookup_order(order_id)
    if not order["found"]:
        return {"queued": False, "order_id": order_id, "error": "no such order"}
    APPROVALS.append({"order_id": order["order_id"], "reason": reason, "status": "waiting for a person"})
    return {"queued": True, "order_id": order["order_id"], "status": "waiting for a person to approve"}


TOOLS["request_refund"] = request_refund
