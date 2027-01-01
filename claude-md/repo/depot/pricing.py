from .money import apply_rate


def price_line(product, qty, discount=0):
    """Tax is worked out for each line, after the discount."""
    gross = product["price"] * qty
    tax = apply_rate(gross - discount, product["tax_bp"])
    return {"sku": product["id"], "category": product["category"], "qty": qty, "unit_price": product["price"],
            "discount": discount, "tax": tax, "total": gross - discount + tax}
