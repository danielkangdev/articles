def print_list(app, order_id):
    """What someone has to fetch for an order, in the order of the shelves."""
    from .orders import order_needs
    order = app.store.get("order", order_id)
    needs = order_needs(app, order)
    pick = app.store.find("pick", order_id) or {"id": order_id}
    pick.update(status="open", warehouse=order["warehouse"], items=[[s, needs[s]] for s in sorted(needs)])
    app.store.put("pick", pick)
    app.events.emit("pick.printed", order_id=order_id)
    return pick["items"]


def withdraw(app, order_id):
    """The list on paper is no longer right."""
    pick = app.store.find("pick", order_id)
    if pick and pick["status"] == "open":
        pick["status"] = "withdrawn"
        app.store.put("pick", pick)
        app.events.emit("pick.withdrawn", order_id=order_id)


def open_lists(app, warehouse):
    return [p for p in app.store.all("pick") if p["status"] == "open" and p["warehouse"] == warehouse]
