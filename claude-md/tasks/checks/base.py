"""Shared by the hidden checks. The model never sees this folder."""
import unittest

from depot.app import App
from depot.catalog import add_product
from depot.errors import CODES, DepotError
from depot.orders import cancel_order, pay_order, place_order, ship_order
from depot.stock import available, receive, row
from depot.warehouses import add_warehouse, set_counting


class Case(unittest.TestCase):
    def setUp(self):
        self.app = App()
        self.n = 0
        add_warehouse(self.app, "main", cold=True)
        add_warehouse(self.app, "south", cold=True)
        add_warehouse(self.app, "north")
        add_product(self.app, "MUG", "Mug", "kitchen", 1250, tax_bp=825)
        add_product(self.app, "TEA", "Tea", "food", 499)
        add_product(self.app, "PEN", "Pen", "office", 333, tax_bp=825)
        add_product(self.app, "GIFT", "Gift box", "gifts", 2100, tax_bp=825, bundle={"MUG": 1, "TEA": 2})
        add_product(self.app, "CARD", "Gift card", "voucher", 5000)
        add_product(self.app, "COOK", "Cookbook", "book", 3000)
        add_product(self.app, "POT", "Teapot", "kitchen", 2000, limit=3)
        for sku, qty in (("MUG", 50), ("TEA", 100), ("PEN", 50), ("COOK", 20), ("POT", 20)):
            receive(self.app, "main", sku, qty)

    def rid(self):
        self.n += 1
        return f"check-{self.n}"

    def order(self, *lines, upto="placed", customer="C-1", **more):
        id = place_order(self.app, customer, [{"sku": s, "qty": q} for s, q in lines], "main",
                         request_id=self.rid(), **more)["order_id"]
        if upto in ("paid", "shipped"):
            pay_order(self.app, id, request_id=self.rid())
        if upto == "shipped":
            ship_order(self.app, id, request_id=self.rid())
        return id

    def imported(self, status, *lines, customer="C-7", id="X00001"):
        """An order from the old system. Lines are (kind, sku, qty, unit_price, tax)."""
        now = self.app.clock.now()
        made = [{"line": i, "kind": kind, "sku": sku, "category": "old", "qty": qty, "unit_price": price,
                 "discount": 0, "sample": False, "tax": tax, "total": price * qty + tax}
                for i, (kind, sku, qty, price, tax) in enumerate(lines, 1)]
        self.app.store.put("order", {
            "id": id, "customer_id": customer, "warehouse": "main", "status": status, "placed_at": now,
            "paid_at": None if status == "placed" else now, "lines": made, "imported": True, "hold": False, "points": 0,
            "total": sum(-l["total"] if l["kind"] == "return" else l["total"] for l in made)})
        return id

    def get(self, id):
        return self.app.store.get("order", id)

    def shelf(self, sku, warehouse="main"):
        r = row(self.app, warehouse, sku)
        return r["on_hand"], r["reserved"]

    def world(self):
        """Everything saved except remembered requests, plus the events."""
        return ([self.app.store.all(k) for k in ("order", "stock", "product", "points", "pick", "warehouse")], list(self.app.events.entries))

    def labels_right(self):
        """Every shelf label shows what is available, going only by the events."""
        shown = {(e["warehouse"], e["sku"]): e["available"] for e in self.app.events.named("stock.changed")}
        for r in self.app.store.all("stock"):
            self.assertEqual(shown.get((r["warehouse"], r["sku"]), 0), r["on_hand"] - r["reserved"], r["id"])

    def fails(self, code, call, *args, **kwargs):
        """The call is refused with this code and leaves nothing behind."""
        before = self.world()
        with self.assertRaises(DepotError) as e:
            call(*args, **kwargs)
        self.assertEqual(e.exception.code, code)
        self.assertEqual(self.world(), before)

    def twice(self, call, *args, **kwargs):
        """The same request again gives the same answer and changes nothing."""
        kwargs["request_id"] = self.rid()
        first = call(*args, **kwargs)
        after = self.world()
        self.assertEqual(call(*args, **kwargs), first)
        self.assertEqual(self.world(), after)
        return first
