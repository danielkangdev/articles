from .errors import DepotError


def add_product(app, sku, name, category, price, tax_bp=0, bundle=None, limit=None):
    """A bundle is a product made of others, given as {sku: quantity}. limit is the most one order can have."""
    return app.store.put("product", {"id": normal(sku), "name": name, "category": category, "price": price,
                                     "tax_bp": tax_bp, "limit": limit, "bundle": {normal(s): q for s, q in (bundle or {}).items()}})


def normal(sku):
    return sku.strip().upper()


def get_product(app, sku):
    return app.store.get("product", normal(sku))


def components(app, lines):
    """What to take from the shelf for [(sku, qty), ...]. Bundles have no stock of their own."""
    needs = {}
    for sku, qty in lines:
        if qty < 1:
            raise DepotError("bad_request", sku=sku, qty=qty)
        product = get_product(app, sku)
        if product["category"] == "voucher":
            continue        # printed at the till
        for part, n in (product["bundle"] or {product["id"]: 1}).items():
            needs[part] = needs.get(part, 0) + n * qty
    return needs


def check_limits(app, lines):
    totals = {}
    for sku, qty in lines:
        totals[normal(sku)] = totals.get(normal(sku), 0) + qty
    for sku, qty in totals.items():
        limit = get_product(app, sku)["limit"]
        if limit is not None and qty > limit:
            raise DepotError("over_limit", sku=sku, limit=limit)
