from .customers import terms
from .errors import DepotError


def send_invoice(app, customer_id):
    """One invoice for everything a wholesale customer has open."""
    if terms(app, customer_id) != "invoice":
        raise DepotError("bad_request", customer_id=customer_id)
    billed = {o for i in app.store.all("invoice") for o in i["orders"]}
    orders = [o for o in app.store.all("order")
              if o["customer_id"] == customer_id and o["status"] == "placed" and o["id"] not in billed]
    if not orders:
        return None
    invoice = {"id": app.store.new_id("invoice"), "customer_id": customer_id, "sent_at": app.clock.now(),
               "orders": [o["id"] for o in orders], "total": sum(o["total"] for o in orders)}
    app.store.put("invoice", invoice)
    app.events.emit("invoice.sent", invoice_id=invoice["id"], total=invoice["total"])
    return invoice["id"]
