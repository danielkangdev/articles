COLUMNS = ("order", "status", "sku", "kind", "qty", "discount", "tax", "total")


def orders_csv(app):
    """Every line of every order, for the accountant's spreadsheet."""
    rows = [COLUMNS]
    for order in app.store.all("order"):
        for l in order["lines"]:
            rows.append([order["id"], order["status"], *(l[c] for c in COLUMNS[2:])])
    return "".join(",".join(str(v) for v in row) + "\n" for row in rows)
