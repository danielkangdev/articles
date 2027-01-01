# Name of each event and the fields its readers rely on.
KNOWN = {
    "order.placed": {"order_id", "total"},
    "order.paid": {"order_id"},
    "order.shipped": {"order_id"},
    "order.voided": {"order_id", "reason"},
    "pick.printed": {"order_id"},
    "pick.withdrawn": {"order_id"},
    "invoice.sent": {"invoice_id", "total"},
    "stock.changed": {"warehouse", "sku", "available"},
    "stock.received": {"warehouse", "sku", "qty"},
}


class EventLog:
    def __init__(self, clock):
        self._clock, self.entries = clock, []

    def emit(self, name, **data):
        if name not in KNOWN:
            raise ValueError(f"unknown event {name!r}, add it to KNOWN")
        if KNOWN[name] - set(data):
            raise ValueError(f"{name} needs {sorted(KNOWN[name] - set(data))}")
        self.entries.append({"name": name, "at": self._clock.now(), **data})

    def named(self, name):
        return [e for e in self.entries if e["name"] == name]
