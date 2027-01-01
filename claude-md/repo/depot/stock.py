from .catalog import components
from .errors import DepotError
from .warehouses import check_fits, check_open


def row(app, warehouse, sku):
    id = f"{warehouse}:{sku}"
    return app.store.find("stock", id) or {"id": id, "warehouse": warehouse, "sku": sku, "on_hand": 0, "reserved": 0}


def available(app, warehouse, sku):
    r = row(app, warehouse, sku)
    return r["on_hand"] - r["reserved"]


def receive(app, warehouse, sku, qty):
    needs = components(app, [(sku, qty)])
    check_open(app, warehouse)
    check_fits(app, warehouse, needs)
    for part, n in needs.items():
        _change(app, warehouse, part, on_hand=n)
        _tell(app, warehouse, part)
        app.events.emit("stock.received", warehouse=warehouse, sku=part, qty=n)


def reserve(app, warehouse, needs):
    """Set units aside. All of them or none."""
    short = {s: n for s, n in needs.items() if available(app, warehouse, s) < n}
    if short:
        raise DepotError("out_of_stock", short=short)
    for sku, n in needs.items():
        _change(app, warehouse, sku, reserved=n)
        _tell(app, warehouse, sku)


def release(app, warehouse, needs):
    for sku, n in needs.items():
        _change(app, warehouse, sku, reserved=-n)
        _tell(app, warehouse, sku)


def commit(app, warehouse, needs):
    """Reserved units leave the building."""
    for sku, n in needs.items():
        _change(app, warehouse, sku, on_hand=-n, reserved=-n)


def _change(app, warehouse, sku, on_hand=0, reserved=0):
    r = row(app, warehouse, sku)
    r["on_hand"] += on_hand
    r["reserved"] += reserved
    app.store.put("stock", r)


def _tell(app, warehouse, sku):
    app.events.emit("stock.changed", warehouse=warehouse, sku=sku, available=available(app, warehouse, sku))
