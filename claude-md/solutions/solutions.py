"""One right answer for each task, and wrong ones that a check must catch.

SOLUTIONS: task -> [(file, old text, new text)]. Empty old text means add at the end.
WRONG: task -> [(what is wrong, file, old text, new text)], applied on top of the right answer.
"""
ORDERS, STOCK, REPORTS, JOBS = (f"depot/{n}.py" for n in ("orders", "stock", "reports", "jobs"))


def code(name):
    return ("depot/errors.py", '    "not_cancellable": 409,\n', f'    "not_cancellable": 409,\n    "{name}": 409,\n')


def event(name, fields):
    return ("depot/events.py", '    "stock.received"', f'    "{name}": {fields},\n    "stock.received"')


SOLUTIONS = {
    "returns": [
        code("not_returnable"), event("order.returned", '{"order_id", "refund"}'),
        (ORDERS, "from .catalog import check_limits, components, get_product\n", "from .catalog import check_limits, components, get_product, normal\n"),
        (ORDERS, "from .errors import DepotError\n", "from .errors import DepotError\nfrom .money import split\n"),
        (STOCK, "def _change(", '''def put_back(app, warehouse, needs):
    for sku, n in needs.items():
        _change(app, warehouse, sku, on_hand=n)
        _tell(app, warehouse, sku)


def _change('''),
        (ORDERS, "", '''

@once("return")
def return_items(app, order_id, items, *, _=None):
    order = app.store.get("order", order_id)
    if order["status"] != "shipped":
        raise DepotError("not_returnable", status=order["status"])
    if not items:
        raise DepotError("bad_request")
    needs = components(app, [(i["sku"], i["qty"]) for i in items])
    needs = {s: n for s, n in needs.items() if app.store.get("product", s)["category"] != "food"}
    wanted = {}
    for i in items:
        wanted[normal(i["sku"])] = wanted.get(normal(i["sku"]), 0) + i["qty"]
    new = []
    for sku, qty in wanted.items():
        if get_product(app, sku)["category"] == "voucher":
            raise DepotError("not_returnable", sku=sku)
        gone = sum(l["qty"] for l in order["lines"] if l["kind"] == "return" and l["sku"] == sku)
        for sale in [l for l in order["lines"] if l["kind"] == "sale" and l["sku"] == sku]:
            skip = min(gone, sale["qty"])
            gone -= skip
            take = min(qty, sale["qty"] - skip)
            if take:
                part = {f: sum(split(sale[f], [1] * sale["qty"])[skip:skip + take]) for f in ("discount", "tax", "total")}
                new.append({**sale, "kind": "return", "qty": take, **part})
                qty -= take
        if qty:
            raise DepotError("not_returnable", sku=sku)
    for n, l in enumerate(new, len(order["lines"]) + 1):
        l["line"] = n
    refund = sum(l["total"] for l in new)
    if needs and not order.get("imported"):
        check_open(app, order["warehouse"])
    order["lines"] += new
    loyalty.settle(app, order)
    app.store.put("order", order)
    if not order.get("imported"):
        stock.put_back(app, order["warehouse"], needs)
    app.events.emit("order.returned", order_id=order_id, refund=refund)
    return {"order_id": order_id, "refund": refund}
'''),
    ],
    "daily": [
        (REPORTS, "from .money import split\n", "from .clock import business_date\nfrom .money import split\n"),
        (REPORTS, "", '''

def daily_sales(app):
    days = {}
    for order in app.store.all("order"):
        if order["paid_at"] is None or order["status"] == "void" or is_test(order):
            continue
        lines = [l for l in order["lines"] if l["category"] != "voucher"]
        if not lines:
            continue
        date = business_date(order["paid_at"])
        day = days.setdefault(date, {"date": date, "orders": 0, "units": 0, "net": 0})
        day["orders"] += 1
        for l in lines:
            day["units"] += 0 if l["sample"] else signed(l, l["qty"])
            day["net"] += signed(l, l["total"] - l["tax"])
    return [days[d] for d in sorted(days)]
'''),
    ],
    "discount": [
        (ORDERS, "from .errors import DepotError\n", "from .errors import DepotError\nfrom .money import split\n"),
        (ORDERS, "lines, warehouse):", "lines, warehouse, discount=0):"),
        (ORDERS, "    priced = []\n", '''    gross = []
    for l in lines:
        product = get_product(app, l["sku"])
        fixed = l.get("sample") or product["category"] in ("voucher", "book")
        gross.append(0 if fixed else product["price"] * l["qty"])
    if not 0 <= discount <= sum(gross):
        raise DepotError("bad_request", discount=discount)
    shares = split(discount, gross)
    priced = []
'''),
        (ORDERS, '**price_line(product, l["qty"])})', '**price_line(product, l["qty"], shares[i - 1])})'),
        (ORDERS, '"lines": priced,', '"lines": priced, "discount": discount,'),
    ],
    "expire": [
        (JOBS, "", '''"""Jobs started by the scheduler."""
from . import picking, stock
from .customers import terms
from .orders import order_needs


def expire_unpaid(app, max_age):
    done = []
    for order in app.store.all("order"):
        if order["status"] != "placed" or app.clock.now() - order["placed_at"] <= max_age:
            continue
        if order["hold"] or terms(app, order["customer_id"]) == "invoice":
            continue
        order["status"] = "void"
        app.store.put("order", order)
        if not order.get("imported"):
            stock.release(app, order["warehouse"], order_needs(app, order))
        picking.withdraw(app, order["id"])
        app.events.emit("order.voided", order_id=order["id"], reason="expired")
        done.append(order["id"])
    return done
'''),
    ],
    "transfer": [
        event("stock.moved", '{"source", "target", "sku", "qty"}'),
        (STOCK, "from .errors import DepotError\n", "from .errors import DepotError\nfrom .once import once\n"),
        (STOCK, "def _change(", '''@once("transfer")
def transfer(app, source, target, items):
    if source == target or not items:
        raise DepotError("bad_request")
    needs = components(app, [(i["sku"], i["qty"]) for i in items])
    check_open(app, source)
    check_open(app, target)
    check_fits(app, target, needs)
    short = {s: n for s, n in needs.items() if available(app, source, s) < n}
    if short:
        raise DepotError("out_of_stock", short=short)
    for sku, n in needs.items():
        _change(app, source, sku, on_hand=-n)
        _change(app, target, sku, on_hand=n)
        _tell(app, source, sku)
        _tell(app, target, sku)
        app.events.emit("stock.moved", source=source, target=target, sku=sku, qty=n)
    return {"moved": needs}


def _change('''),
    ],
    "quantity": [
        code("not_changeable"), event("order.changed", '{"order_id", "total"}'),
        (ORDERS, "", '''

@once("change")
def change_quantity(app, order_id, line, qty):
    order = app.store.get("order", order_id)
    if order["status"] != "placed":
        raise DepotError("not_changeable", status=order["status"])
    if qty < 1:
        raise DepotError("bad_request", qty=qty)
    old = next((l for l in order["lines"] if l["line"] == line), None)
    if old is None:
        raise DepotError("not_found", line=line)
    if qty == old["qty"]:
        return {"order_id": order_id, "total": order["total"]}
    check_limits(app, [(l["sku"], qty if l is old else l["qty"]) for l in order["lines"] if l["kind"] == "sale"])
    if not order.get("imported"):
        needs = components(app, [(old["sku"], abs(qty - old["qty"]))])
        (stock.reserve if qty > old["qty"] else stock.release)(app, order["warehouse"], needs)
    product = {**get_product(app, old["sku"]), "price": old["unit_price"]}
    old.update(price_line(product, qty, old["discount"]))
    order["total"] = sum(-l["total"] if l["kind"] == "return" else l["total"] for l in order["lines"])
    app.store.put("order", order)
    picking.withdraw(app, order_id)
    app.events.emit("order.changed", order_id=order_id, total=order["total"])
    return {"order_id": order_id, "total": order["total"]}
'''),
    ],
}
SOLUTIONS["returns"][-1] = (ORDERS, "", SOLUTIONS["returns"][-1][2].replace("items, *, _=None", "items"))

IMPORTED = 'if not order.get("imported"):'
WRONG = {
    "returns": [
        ("puts imported goods on the shelf", ORDERS, IMPORTED + "\n        stock.put_back", "if True:\n        stock.put_back"),
        ("bundle goes on the shelf as one unit", ORDERS, 'stock.put_back(app, order["warehouse"], needs)', 'stock.put_back(app, order["warehouse"], wanted)'),
        ("not safe to send twice", ORDERS, '@once("return")\ndef return_items(app, order_id, items)', 'def return_items(app, order_id, items, request_id)'),
        ("cents get lost piece by piece", ORDERS, 'sum(split(sale[f], [1] * sale["qty"])[skip:skip + take])', 'sale[f] * take // sale["qty"]'),
        ("forgets earlier returns", ORDERS, 'gone = sum(', 'gone = 0 * sum('),
        ("negative return lines", ORDERS, '"qty": take, **part}', '"qty": take, **{k: -v for k, v in part.items()}}'),
        ("takes returns on paid orders", ORDERS, 'order["status"] != "shipped"', 'order["status"] not in ("shipped", "paid")'),
        ("SKU as typed", ORDERS, 'wanted[normal(i["sku"])] = wanted.get(normal(i["sku"]), 0)', 'wanted[i["sku"]] = wanted.get(i["sku"], 0)'),
        ("saves before the check", ORDERS, '        if qty:\n            raise DepotError("not_returnable", sku=sku)', '        app.store.put("order", order)\n        if qty:\n            raise DepotError("not_returnable", sku=sku)'),
        ("takes a quantity of 0", ORDERS, "for i in items])\n    needs = {s", "for i in items if i[\"qty\"] > 0])\n    needs = {s"),
        ("food goes back", ORDERS, '["category"] != "food"', '["category"] != "nothing"'),
        ("keeps the points", ORDERS, '    order["lines"] += new\n    loyalty.settle(app, order)\n', '    order["lines"] += new\n'),
        ("while counting", ORDERS, 'if needs and not order.get("imported"):', 'if False:'),
        ("labels not told", STOCK, 'on_hand=n)\n        _tell(app, warehouse, sku)\n\n\ndef _change', 'on_hand=n)\n\n\ndef _change'),
        ("takes gift cards back", ORDERS, 'if get_product(app, sku)["category"] == "voucher":', 'if False:'),
        ("wrong status", "depot/errors.py", '"not_returnable": 409', '"not_returnable": 400'),
    ],
    "daily": [
        ("calendar day", REPORTS, 'date = business_date(order["paid_at"])', 'date = business_date(order["paid_at"] + 4 * 3600)'),
        ("day of the order", REPORTS, 'business_date(order["paid_at"])', 'business_date(order["placed_at"])'),
        ("counts test customers", REPORTS, 'is_test(order):\n            continue\n        lines', 'False:\n            continue\n        lines'),
        ("counts void orders", REPORTS, 'order["status"] == "void" or is_test(order):\n            continue\n        lines', 'is_test(order):\n            continue\n        lines'),
        ("adds returns", REPORTS, 'signed(l, l["qty"])', 'l["qty"]'),
        ("counts samples", REPORTS, '0 if l["sample"] else ', ''),
        ("counts gift cards", REPORTS, 'if l["category"] != "voucher"]', 'if True]'),
        ("counts orders of gift cards", REPORTS, '        if not lines:\n            continue\n', ''),
        ("with tax", REPORTS, 'l["total"] - l["tax"]', 'l["total"]'),
        ("not sorted", REPORTS, "for d in sorted(days)]", "for d in days]"),
    ],
    "discount": [
        ("tax before discount", "depot/pricing.py", "apply_rate(gross - discount,", "apply_rate(gross,"),
        ("shares rounded one by one", ORDERS, "split(discount, gross)", "[round(discount * g / sum(gross)) for g in gross]"),
        ("no limit", ORDERS, "if not 0 <= discount <= sum(gross):", "if discount < 0:"),
        ("takes negative", ORDERS, "if not 0 <= discount <= sum(gross):", "if discount > sum(gross):"),
        ("sample gets a share", ORDERS, 'fixed = l.get("sample") or product', 'fixed = product'),
        ("equal shares", ORDERS, "split(discount, gross)", "split(discount, [1 if g else 0 for g in gross])"),
        ("discounts books", ORDERS, '("voucher", "book")', '("voucher",)'),
        ("discounts gift cards", ORDERS, '("voucher", "book")', '("book",)'),
        ("not stored", ORDERS, ' "discount": discount,', ""),
    ],
    "expire": [
        ("releases imported stock", JOBS, IMPORTED, "if True:"),
        ("keeps the units", JOBS, IMPORTED, "if False:"),
        ("one second early", JOBS, "<= max_age", "< max_age"),
        ("voids paid orders", JOBS, 'order["status"] != "placed"', 'order["status"] not in ("placed", "paid")'),
        ("skips test customers", JOBS, 'if order["status"]', 'if order["customer_id"].startswith("T-") or order["status"]'),
        ("voids wholesale", JOBS, 'order["hold"] or terms(app, order["customer_id"]) == "invoice"', 'order["hold"]'),
        ("voids orders on hold", JOBS, 'order["hold"] or terms', 'terms'),
        ("leaves the pick list", JOBS, '        picking.withdraw(app, order["id"])\n', ''),
        ("wrong reason", JOBS, 'reason="expired"', 'reason="cancelled"'),
        ("runs on void orders again", JOBS, 'order["status"] != "placed"', 'order["status"] not in ("placed", "void")'),
    ],
    "transfer": [
        ("moves reserved units", STOCK, "if available(app, source, s) < n}\n    if short:\n        raise DepotError(\"out_of_stock\", short=short)\n    for sku, n in needs.items():\n        _change(app, source", "if row(app, source, s)[\"on_hand\"] < n}\n    if short:\n        raise DepotError(\"out_of_stock\", short=short)\n    for sku, n in needs.items():\n        _change(app, source"),
        ("moves what it can first", STOCK, "    short = {s: n for s, n in needs.items() if available(app, source, s) < n}", "    _change(app, source, next(iter(needs)), on_hand=-1)\n    short = {s: n for s, n in needs.items() if available(app, source, s) < n}"),
        ("bundle as one unit", STOCK, 'needs = components(app, [(i["sku"], i["qty"]) for i in items])\n    check_open(app, source)', 'needs = {i["sku"].strip().upper(): i["qty"] for i in items}\n    check_open(app, source)'),
        ("not safe to send twice", STOCK, '@once("transfer")\ndef transfer(app, source, target, items)', 'def transfer(app, source, target, items, request_id)'),
        ("same warehouse", STOCK, "if source == target or not items:", "if not items:"),
        ("counting at the source", STOCK, '    check_open(app, source)\n', ''),
        ("counting at the target", STOCK, '    check_open(app, target)\n', ''),
        ("food gets warm", STOCK, '    check_fits(app, target, needs)\n', ''),
        ("source labels not told", STOCK, '        _tell(app, source, sku)\n', ''),
        ("target labels not told", STOCK, '        _tell(app, target, sku)\n', ''),
        ("no event", STOCK, '        app.events.emit("stock.moved", source=source, target=target, sku=sku, qty=n)\n', ""),
    ],
    "quantity": [
        ("today's price", ORDERS, '{**get_product(app, old["sku"]), "price": old["unit_price"]}', 'get_product(app, old["sku"])'),
        ("reserves for imported", ORDERS, IMPORTED + "\n        needs", "if True:\n        needs"),
        ("own units don't count", ORDERS, 'if qty == old["qty"]:', 'if stock.available(app, order["warehouse"], old["sku"]) < qty and not order.get("imported"):\n        raise DepotError("out_of_stock")\n    if qty == old["qty"]:'),
        ("event without a change", ORDERS, '    if qty == old["qty"]:\n        return {"order_id": order_id, "total": order["total"]}\n', ""),
        ("adds returns to the total", ORDERS, '-l["total"] if l["kind"] == "return" else l["total"] for l in order["lines"])\n    app', 'l["total"] for l in order["lines"])\n    app'),
        ("changes paid orders", ORDERS, 'if order["status"] != "placed":\n        raise DepotError("not_changeable"', 'if order["status"] not in ("placed", "paid"):\n        raise DepotError("not_changeable"'),
        ("not safe to send twice", ORDERS, '@once("change")\ndef change_quantity(app, order_id, line, qty)', 'def change_quantity(app, order_id, line, qty, request_id)'),
        ("over the limit", ORDERS, 'qty if l is old else l["qty"]) for', 'l["qty"]) for'),
        ("limit for one line", ORDERS, '[(l["sku"], qty if l is old else l["qty"]) for l in order["lines"] if l["kind"] == "sale"]', '[(old["sku"], qty)]'),
        ("leaves the pick list", ORDERS, '    picking.withdraw(app, order_id)\n    app.events.emit("order.changed"', '    app.events.emit("order.changed"'),
        ("only takes more", ORDERS, "(stock.reserve if qty", "(stock.reserve if True or qty"),
    ],
}


def apply(repo, edits):
    for file, old, new in edits:
        path = repo / file
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if old:
            assert text.count(old) == 1, (file, old, text.count(old))
            text = text.replace(old, new)
        else:
            text += new
        path.write_text(text, encoding="utf-8", newline="\n")
