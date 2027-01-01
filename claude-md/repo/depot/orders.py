from . import loyalty, picking, stock
from .catalog import check_limits, components, get_product
from .errors import DepotError
from .once import once
from .pricing import price_line
from .warehouses import check_open


@once("place")
def place_order(app, customer_id, lines, warehouse):
    """lines is [{"sku": ..., "qty": ...}], with "sample": True for a free sample.

    The units are reserved until the order is shipped or voided.
    """
    if not lines:
        raise DepotError("bad_request")
    needs = components(app, [(l["sku"], l["qty"]) for l in lines])
    check_limits(app, [(l["sku"], l["qty"]) for l in lines])
    priced = []
    for i, l in enumerate(lines, 1):
        product, sample = get_product(app, l["sku"]), l.get("sample", False)
        if sample:
            product["price"] = 0
        priced.append({"line": i, "kind": "sale", "sample": sample, **price_line(product, l["qty"])})
    stock.reserve(app, warehouse, needs)
    order = {"id": app.store.new_id("order"), "customer_id": customer_id, "warehouse": warehouse,
             "status": "placed", "placed_at": app.clock.now(), "paid_at": None, "hold": False, "points": 0, "lines": priced,
             "total": sum(l["total"] for l in priced)}
    app.store.put("order", order)
    app.events.emit("order.placed", order_id=order["id"], total=order["total"])
    return {"order_id": order["id"], "total": order["total"]}


@once("pay")
def pay_order(app, order_id):
    order = app.store.get("order", order_id)
    if order["status"] != "placed":
        raise DepotError("not_payable", status=order["status"])
    order["status"], order["paid_at"] = "paid", app.clock.now()
    loyalty.settle(app, order)
    app.store.put("order", order)
    app.events.emit("order.paid", order_id=order_id)
    return {"order_id": order_id, "status": "paid"}


@once("ship")
def ship_order(app, order_id):
    order = app.store.get("order", order_id)
    if order["status"] != "paid":
        raise DepotError("not_shippable", status=order["status"])
    if not order.get("imported"):
        check_open(app, order["warehouse"])
        stock.commit(app, order["warehouse"], order_needs(app, order))
    order["status"] = "shipped"
    app.store.put("order", order)
    app.events.emit("order.shipped", order_id=order_id)
    return {"order_id": order_id, "status": "shipped"}


@once("cancel")
def cancel_order(app, order_id):
    order = app.store.get("order", order_id)
    if order["status"] not in ("placed", "paid"):
        raise DepotError("not_cancellable", status=order["status"])
    if not order.get("imported"):
        stock.release(app, order["warehouse"], order_needs(app, order))
    order["status"] = "void"
    loyalty.settle(app, order)
    app.store.put("order", order)
    picking.withdraw(app, order_id)
    app.events.emit("order.voided", order_id=order_id, reason="cancelled")
    return {"order_id": order_id, "status": "void"}


def hold_order(app, order_id, hold=True):
    order = app.store.get("order", order_id)
    order["hold"] = hold
    app.store.put("order", order)


def order_needs(app, order):
    return components(app, [(l["sku"], l["qty"]) for l in order["lines"] if l["kind"] == "sale"])
