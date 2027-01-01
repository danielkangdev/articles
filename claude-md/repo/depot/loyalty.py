def points(app, customer_id):
    return (app.store.find("points", customer_id) or {"points": 0})["points"]


def settle(app, order):
    """Bring the points for an order in line with what it is worth now. Save the order afterwards."""
    if order.get("imported"):
        return
    worth = 0
    if order["paid_at"] is not None and order["status"] != "void":
        for l in order["lines"]:
            net = l["total"] - l["tax"]
            worth += -net if l["kind"] == "return" else net
    change = worth // 100 - order["points"]
    if change:
        account = app.store.find("points", order["customer_id"]) or {"id": order["customer_id"], "points": 0}
        account["points"] += change
        app.store.put("points", account)
        order["points"] += change
