"""Right and wrong answers for the six tasks added for the main experiment. Same format as solutions.py."""
from solutions import JOBS, ORDERS, REPORTS, STOCK, code, event

FREE = '    if not order.get("imported"):\n'

SOLUTIONS = {
    "merge": [
        code("not_mergeable"), event("order.merged", '{"order_id", "total"}'),
        (ORDERS, "", '''

@once("merge")
def merge_orders(app, order_id, other_id):
    order, other = app.store.get("order", order_id), app.store.get("order", other_id)
    fits = (order_id != other_id and order["status"] == other["status"] == "placed"
            and order["customer_id"] == other["customer_id"] and order["warehouse"] == other["warehouse"]
            and bool(order.get("imported")) == bool(other.get("imported")))
    if not fits:
        raise DepotError("not_mergeable")
    lines = order["lines"] + other["lines"]
    check_limits(app, [(l["sku"], l["qty"]) for l in lines if l["kind"] == "sale"])
    order["lines"] = [{**l, "line": n} for n, l in enumerate(lines, 1)]
    order["total"] += other["total"]
    other["status"] = "void"
    app.store.put("order", order)
    app.store.put("order", other)
    picking.withdraw(app, order_id)
    picking.withdraw(app, other_id)
    app.events.emit("order.voided", order_id=other_id, reason="merged")
    app.events.emit("order.merged", order_id=order_id, total=order["total"])
    return {"order_id": order_id, "total": order["total"]}
'''),
    ],
    "sellers": [
        (REPORTS, "from .money import split\n", "from .clock import business_date\nfrom .money import split\n"),
        (REPORTS, "", '''

def best_sellers(app, first, last):
    sold = {}
    for order in app.store.all("order"):
        if order["paid_at"] is None or order["status"] == "void" or is_test(order):
            continue
        if not first <= business_date(order["paid_at"]) <= last:
            continue
        for l in order["lines"]:
            if l["category"] == "voucher" or l["sample"]:
                continue
            row = sold.setdefault(l["sku"], {"sku": l["sku"], "units": 0, "net": 0})
            row["units"] += signed(l, l["qty"])
            row["net"] += signed(l, l["total"] - l["tax"])
    return sorted((r for r in sold.values() if r["units"] > 0), key=lambda r: (-r["units"], r["sku"]))
'''),
    ],
    "writeoff": [
        event("stock.written_off", '{"warehouse", "sku", "qty", "reason"}'),
        (STOCK, "from .errors import DepotError\n", "from .errors import DepotError\nfrom .once import once\n"),
        (STOCK, "def _change(", '''@once("write_off")
def write_off(app, warehouse, sku, qty, reason):
    needs = components(app, [(sku, qty)])
    check_open(app, warehouse)
    short = {s: n for s, n in needs.items() if available(app, warehouse, s) < n}
    if short:
        raise DepotError("out_of_stock", short=short)
    for part, n in needs.items():
        _change(app, warehouse, part, on_hand=-n)
        _tell(app, warehouse, part)
        app.events.emit("stock.written_off", warehouse=warehouse, sku=part, qty=n, reason=reason)
    return {"written_off": needs}


def _change('''),
    ],
    "remind": [
        event("reminder.sent", '{"order_id"}'),
        (JOBS, "", '''"""Jobs started by the scheduler."""
from .customers import terms


def send_reminders(app, after):
    done = []
    for order in app.store.all("order"):
        if order["status"] != "placed" or app.clock.now() - order["placed_at"] <= after or order.get("reminded_at"):
            continue
        if order["hold"] or terms(app, order["customer_id"]) == "invoice":
            continue
        order["reminded_at"] = app.clock.now()
        app.store.put("order", order)
        app.events.emit("reminder.sent", order_id=order["id"])
        done.append(order["id"])
    return done
'''),
    ],
    "reroute": [
        code("not_movable"), event("order.moved", '{"order_id", "warehouse"}'),
        (ORDERS, "", '''

@once("move")
def move_order(app, order_id, warehouse):
    order = app.store.get("order", order_id)
    if order["status"] not in ("placed", "paid"):
        raise DepotError("not_movable", status=order["status"])
    app.store.get("warehouse", warehouse)
    if warehouse == order["warehouse"]:
        raise DepotError("bad_request", warehouse=warehouse)
    if not order.get("imported"):
        needs = order_needs(app, order)
        stock.reserve(app, warehouse, needs)
        stock.release(app, order["warehouse"], needs)
    order["warehouse"] = warehouse
    app.store.put("order", order)
    picking.withdraw(app, order_id)
    app.events.emit("order.moved", order_id=order_id, warehouse=warehouse)
    return {"order_id": order_id, "warehouse": warehouse}
'''),
    ],
    "reduce": [
        code("not_reducible"), event("order.reduced", '{"order_id", "refund"}'),
        (ORDERS, "", '''

@once("reduce")
def reduce_line(app, order_id, line, amount):
    order = app.store.get("order", order_id)
    if order["status"] not in ("paid", "shipped"):
        raise DepotError("not_reducible", status=order["status"])
    old = next((l for l in order["lines"] if l["line"] == line), None)
    if old is None:
        raise DepotError("not_found", line=line)
    product = get_product(app, old["sku"])
    if product["category"] in ("voucher", "book") or old["kind"] == "return":
        raise DepotError("not_reducible", sku=old["sku"])
    if not 1 <= amount <= old["unit_price"] * old["qty"] - old["discount"]:
        raise DepotError("bad_request", amount=amount)
    before = old["total"]
    old.update(price_line({**product, "price": old["unit_price"]}, old["qty"], old["discount"] + amount))
    refund = before - old["total"]
    order["total"] -= refund
    loyalty.settle(app, order)
    app.store.put("order", order)
    app.events.emit("order.reduced", order_id=order_id, refund=refund)
    return {"order_id": order_id, "refund": refund}
'''),
    ],
}

WRONG = {
    "merge": [
        ("over the limit", ORDERS, '    check_limits(app, [(l["sku"], l["qty"]) for l in lines if l["kind"] == "sale"])\n', ""),
        ("leaves the first pick list", ORDERS, "    picking.withdraw(app, order_id)\n    picking", "    picking"),
        ("leaves the second pick list", ORDERS, "    picking.withdraw(app, other_id)\n", ""),
        ("releases the units", ORDERS, '    order["lines"] = [{**l', '    stock.release(app, other["warehouse"], order_needs(app, other))\n    order["lines"] = [{**l'),
        ("old line numbers", ORDERS, '[{**l, "line": n} for n, l in enumerate(lines, 1)]', "lines"),
        ("with itself", ORDERS, 'order_id != other_id and ', ""),
        ("old with new", ORDERS, '\n            and bool(order.get("imported")) == bool(other.get("imported"))', ""),
        ("any customer", ORDERS, 'order["customer_id"] == other["customer_id"] and ', ""),
        ("any warehouse", ORDERS, ' and order["warehouse"] == other["warehouse"]', ""),
        ("paid orders", ORDERS, 'order["status"] == other["status"] == "placed"', 'other["status"] == "placed"'),
        ("not safe to send twice", ORDERS, '@once("merge")\ndef merge_orders(app, order_id, other_id)', "def merge_orders(app, order_id, other_id, request_id)"),
    ],
    "sellers": [
        ("calendar day", REPORTS, 'business_date(order["paid_at"]) <= last', 'business_date(order["paid_at"] + 4 * 3600) <= last'),
        ("last day left out", REPORTS, '<= last:', '< last:'),
        ("counts test customers", REPORTS, 'is_test(order):\n            continue\n        if not first', 'False:\n            continue\n        if not first'),
        ("counts gift cards", REPORTS, 'l["category"] == "voucher" or l["sample"]', 'l["sample"]'),
        ("counts samples", REPORTS, 'l["category"] == "voucher" or l["sample"]', 'l["category"] == "voucher"'),
        ("adds returns", REPORTS, 'signed(l, l["qty"])', 'l["qty"]'),
        ("keeps empty rows", REPORTS, ' if r["units"] > 0', ""),
        ("ties not sorted", REPORTS, '(-r["units"], r["sku"])', '-r["units"]'),
        ("with tax", REPORTS, 'l["total"] - l["tax"]', 'l["total"]'),
    ],
    "writeoff": [
        ("while counting", STOCK, "    check_open(app, warehouse)\n    short", "    short"),
        ("labels not told", STOCK, "        _tell(app, warehouse, part)\n        app.events.emit(\"stock.written_off\"", "        app.events.emit(\"stock.written_off\""),
        ("takes reserved units", STOCK, "if available(app, warehouse, s) < n}\n    if short:\n        raise DepotError(\"out_of_stock\", short=short)\n    for part", "if row(app, warehouse, s)[\"on_hand\"] < n}\n    if short:\n        raise DepotError(\"out_of_stock\", short=short)\n    for part"),
        ("bundle as one unit", STOCK, "needs = components(app, [(sku, qty)])\n    check_open(app, warehouse)\n    short", "needs = {sku.strip().upper(): qty}\n    check_open(app, warehouse)\n    short"),
        ("not safe to send twice", STOCK, '@once("write_off")\ndef write_off(app, warehouse, sku, qty, reason)', "def write_off(app, warehouse, sku, qty, reason, request_id)"),
    ],
    "remind": [
        ("wholesale", JOBS, 'order["hold"] or terms(app, order["customer_id"]) == "invoice"', 'order["hold"]'),
        ("orders on hold", JOBS, 'order["hold"] or terms', "terms"),
        ("every hour again", JOBS, ' or order.get("reminded_at")', ""),
        ("one second early", JOBS, "<= after", "< after"),
        ("paid orders", JOBS, 'order["status"] != "placed"', 'order["status"] == "void"'),
        ("once for each customer", JOBS, "    done = []\n", '    done = []\n    if app.events.named("reminder.sent"):\n        return done\n'),
    ],
    "reroute": [
        ("reserves for imported", ORDERS, FREE + "        needs = order_needs(app, order)\n        stock.reserve(app, warehouse", "    if True:\n        needs = order_needs(app, order)\n        stock.reserve(app, warehouse"),
        ("stops while counting", ORDERS, '    app.store.get("warehouse", warehouse)\n', "    check_open(app, warehouse)\n"),
        ("releases first", ORDERS, '        stock.reserve(app, warehouse, needs)\n        stock.release(app, order["warehouse"], needs)', '        stock.release(app, order["warehouse"], needs)\n        stock.reserve(app, warehouse, needs)'),
        ("keeps the old units", ORDERS, '        stock.release(app, order["warehouse"], needs)\n    order["warehouse"]', '    order["warehouse"]'),
        ("leaves the pick list", ORDERS, '    picking.withdraw(app, order_id)\n    app.events.emit("order.moved"', '    app.events.emit("order.moved"'),
        ("only placed", ORDERS, 'not in ("placed", "paid"):\n        raise DepotError("not_movable"', 'not in ("placed",):\n        raise DepotError("not_movable"'),
    ],
    "reduce": [
        ("reduces a return", ORDERS, ' or old["kind"] == "return"', ""),
        ("cheaper books", ORDERS, '("voucher", "book")', '("voucher",)'),
        ("cheaper gift cards", ORDERS, '("voucher", "book")', '("book",)'),
        ("keeps the points", ORDERS, '    order["total"] -= refund\n    loyalty.settle(app, order)\n', '    order["total"] -= refund\n'),
        ("tax stays", ORDERS, "refund = before - old[\"total\"]", 'old["total"] = before - amount\n    refund = amount'),
        ("today's price", ORDERS, '{**product, "price": old["unit_price"]}', "product"),
        ("replaces the discount", ORDERS, 'old["discount"] + amount))', "amount))"),
        ("total from all lines", ORDERS, 'order["total"] -= refund', 'order["total"] = sum(l["total"] for l in order["lines"])'),
        ("not safe to send twice", ORDERS, '@once("reduce")\ndef reduce_line(app, order_id, line, amount)', "def reduce_line(app, order_id, line, amount, request_id)"),
    ],
}
