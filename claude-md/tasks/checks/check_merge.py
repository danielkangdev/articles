from depot.orders import cancel_order, merge_orders
from depot.picking import open_lists, print_list

from .base import CODES, Case


class Merge(Case):
    def merge(self, a, b):
        return merge_orders(self.app, a, b, request_id=self.rid())

    def test_moves_the_lines(self):
        a, b = self.order(("MUG", 1), ("TEA", 1)), self.order(("PEN", 2))
        total = self.get(a)["total"] + self.get(b)["total"]
        self.assertEqual(self.merge(a, b), {"order_id": a, "total": total})
        saved = self.get(a)
        self.assertEqual([(l["line"], l["sku"], l["qty"]) for l in saved["lines"]], [(1, "MUG", 1), (2, "TEA", 1), (3, "PEN", 2)])
        self.assertEqual((saved["total"], saved["status"], self.get(b)["status"]), (total, "placed", "void"))
        self.assertEqual([(e["order_id"], e["reason"]) for e in self.app.events.named("order.voided")], [(b, "merged")])
        self.assertEqual([(e["order_id"], e["total"]) for e in self.app.events.named("order.merged")], [(a, total)])

    def test_units_stay_reserved_once(self):
        a, b = self.order(("MUG", 1)), self.order(("MUG", 2), ("GIFT", 1))
        self.merge(a, b)
        self.assertEqual((self.shelf("MUG"), self.shelf("TEA")), ((50, 4), (100, 2)))
        self.labels_right()
        cancel_order(self.app, a, request_id=self.rid())
        self.assertEqual((self.shelf("MUG"), self.shelf("TEA")), ((50, 0), (100, 0)))

    def test_keeps_the_price(self):
        a, b = self.order(("TEA", 1)), self.order(("MUG", 1))
        mug = self.app.store.get("product", "MUG")
        mug["price"] = 9999
        self.app.store.put("product", mug)
        self.assertEqual(self.merge(a, b)["total"], 499 + 1353)

    def test_limit(self):
        self.fails("over_limit", self.merge, self.order(("POT", 2)), self.order(("POT", 2)))
        self.merge(self.order(("POT", 1)), self.order(("POT", 2)))

    def test_pick_lists(self):
        a, b = self.order(("MUG", 1)), self.order(("PEN", 1))
        print_list(self.app, a)
        print_list(self.app, b)
        self.merge(a, b)
        self.assertEqual(open_lists(self.app, "main"), [])

    def test_not_mergeable(self):
        a = self.order(("MUG", 1))
        self.fails("not_mergeable", self.merge, a, self.order(("MUG", 1), upto="paid"))
        self.fails("not_mergeable", self.merge, self.order(("MUG", 1), upto="paid"), a)
        self.fails("not_mergeable", self.merge, a, self.order(("MUG", 1), customer="C-2"))
        void = self.order(("MUG", 1))
        cancel_order(self.app, void, request_id=self.rid())
        self.fails("not_mergeable", self.merge, a, void)

    def test_other_warehouse(self):
        a, b = self.order(("MUG", 1)), self.order(("MUG", 1))
        other = self.get(b)
        other["warehouse"] = "south"
        self.app.store.put("order", other)
        self.fails("not_mergeable", self.merge, a, b)

    def test_with_itself(self):
        a = self.order(("MUG", 1))
        self.fails("not_mergeable", self.merge, a, a)

    def test_old_system_with_new(self):
        a, b = self.order(("MUG", 1), customer="C-7"), self.imported("placed", ("sale", "PEN", 1, 300, 0))
        self.fails("not_mergeable", self.merge, a, b)
        self.fails("not_mergeable", self.merge, b, a)

    def test_twice(self):
        a, b = self.order(("MUG", 1)), self.order(("PEN", 1))
        self.twice(merge_orders, self.app, a, b)

    def test_status_for_clients(self):
        self.assertEqual(CODES["not_mergeable"], 409)
