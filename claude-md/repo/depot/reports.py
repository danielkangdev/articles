from .money import split


def is_test(order):
    return order["customer_id"].startswith("T-")


def signed(line, value):
    """Return lines are stored with positive numbers, like sales."""
    return -value if line["kind"] == "return" else value


def customer_spend(app):
    """What each customer has paid, tax included."""
    spend = {}
    for order in app.store.all("order"):
        if order["paid_at"] is None or order["status"] == "void" or is_test(order):
            continue
        total = sum(signed(l, l["total"]) for l in order["lines"])
        spend[order["customer_id"]] = spend.get(order["customer_id"], 0) + total
    return spend


def share_of_freight(freight, orders):
    """Spread one freight bill over several orders by value."""
    return dict(zip([o["id"] for o in orders], split(freight, [o["total"] for o in orders])))
