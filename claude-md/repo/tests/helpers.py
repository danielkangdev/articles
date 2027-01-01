from depot.app import App
from depot.catalog import add_product
from depot.orders import pay_order, place_order, ship_order
from depot.stock import receive
from depot.warehouses import add_warehouse


def shop():
    """Two products, one bundle of both, and stock in the main warehouse."""
    app = App()
    add_warehouse(app, "main", cold=True)
    add_product(app, "MUG", "Mug", "kitchen", 1250, tax_bp=825)
    add_product(app, "TEA", "Tea", "food", 499)
    add_product(app, "GIFT", "Gift box", "gifts", 2100, tax_bp=825, bundle={"MUG": 1, "TEA": 2})
    receive(app, "main", "MUG", 50)
    receive(app, "main", "TEA", 100)
    return app


def order(app, *lines, customer="C-1", upto="placed", tag=""):
    """Place an order for ("MUG", 2), ... and take it as far as `upto`."""
    n = f"{tag}{len(app.store.all('order'))}"
    id = place_order(app, customer, [{"sku": s, "qty": q} for s, q in lines], "main", request_id=n)["order_id"]
    if upto in ("paid", "shipped"):
        pay_order(app, id, request_id=n)
    if upto == "shipped":
        ship_order(app, id, request_id=n)
    return id
