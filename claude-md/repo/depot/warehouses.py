from .errors import DepotError


def add_warehouse(app, id, cold=False):
    return app.store.put("warehouse", {"id": id, "cold": cold, "counting": False})


def set_counting(app, id, counting):
    warehouse = app.store.get("warehouse", id)
    warehouse["counting"] = counting
    app.store.put("warehouse", warehouse)


def check_open(app, id):
    if app.store.get("warehouse", id)["counting"]:
        raise DepotError("counting", warehouse=id)


def check_fits(app, id, skus):
    """Can these products be kept here?"""
    if app.store.get("warehouse", id)["cold"]:
        return
    for sku in skus:
        if app.store.get("product", sku)["category"] == "food":
            raise DepotError("wrong_warehouse", warehouse=id, sku=sku)
