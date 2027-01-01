from .errors import DepotError

TERMS = ("prepaid", "invoice")


def add_customer(app, id, name, email="", terms="prepaid"):
    if terms not in TERMS:
        raise DepotError("bad_request", terms=terms)
    return app.store.put("customer", {"id": id, "name": name, "email": email, "terms": terms})


def terms(app, customer_id):
    """Customers from the web shop have no record until they ask for one."""
    return (app.store.find("customer", customer_id) or {"terms": "prepaid"})["terms"]


def rename(app, customer_id, name):
    customer = app.store.get("customer", customer_id)
    customer["name"] = name
    app.store.put("customer", customer)
