from .catalog import normal
from .stock import available, receive


def add_supplier(app, id, name, skus, days):
    return app.store.put("supplier", {"id": id, "name": name, "skus": [normal(s) for s in skus], "days": days})


def to_order(app, warehouse, levels):
    """What to buy, as {supplier: {sku: qty}}. levels is {sku: how many we want to have}."""
    wanted = {}
    for supplier in app.store.all("supplier"):
        for sku in supplier["skus"]:
            missing = levels.get(sku, 0) - available(app, warehouse, sku)
            if missing > 0:
                wanted.setdefault(supplier["id"], {})[sku] = missing
    return wanted


def delivery(app, warehouse, note):
    """Book everything on a delivery note, [(sku, qty), ...]."""
    for sku, qty in note:
        receive(app, warehouse, sku, qty)
