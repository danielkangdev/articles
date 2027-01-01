from depot.loyalty import points
from depot.orders import reduce_line
from depot.reports import customer_spend

from .base import CODES, Case, cancel_order


class Reduce(Case):
    def cut(self, id, line, amount):
        return reduce_line(self.app, id, line, amount, request_id=self.rid())

    def test_refund_with_tax(self):
        id = self.order(("TEA", 1), ("MUG", 2), upto="shipped")
        self.assertEqual(self.cut(id, 2, 500), {"order_id": id, "refund": 541})
        saved = self.get(id)
        line = saved["lines"][1]
        self.assertEqual((line["discount"], line["tax"], line["total"], saved["total"]), (500, 165, 2165, 499 + 2165))
        self.assertEqual(customer_spend(self.app), {"C-1": 499 + 2165})
        self.assertEqual([(e["order_id"], e["refund"]) for e in self.app.events.named("order.reduced")], [(id, 541)])

    def test_again(self):
        id = self.order(("MUG", 1), upto="paid")
        paid = self.get(id)["total"]
        self.assertEqual(self.cut(id, 1, 333)["refund"] + self.cut(id, 1, 333)["refund"] + self.cut(id, 1, 584)["refund"], paid)
        self.assertEqual((self.get(id)["total"], self.get(id)["lines"][0]["discount"]), (0, 1250))

    def test_limits(self):
        id = self.order(("MUG", 1), upto="paid")
        self.fails("bad_request", self.cut, id, 1, 1251)
        self.fails("bad_request", self.cut, id, 1, 0)
        self.cut(id, 1, 1000)
        self.fails("bad_request", self.cut, id, 1, 251)

    def test_only_paid(self):
        id = self.order(("MUG", 1))
        self.fails("not_reducible", self.cut, id, 1, 100)
        cancel_order(self.app, id, request_id=self.rid())
        self.fails("not_reducible", self.cut, id, 1, 100)

    def test_books(self):
        self.fails("not_reducible", self.cut, self.order(("COOK", 1), upto="shipped"), 1, 100)

    def test_gift_cards(self):
        self.fails("not_reducible", self.cut, self.order(("CARD", 1), upto="paid"), 1, 100)

    def test_points(self):
        id = self.order(("MUG", 2), upto="paid")
        self.cut(id, 1, 50)
        self.assertEqual(points(self.app, "C-1"), 24)
        self.cut(id, 1, 40)
        self.assertEqual(points(self.app, "C-1"), 24)

    def test_keeps_the_price(self):
        id = self.order(("MUG", 2), upto="paid")
        mug = self.app.store.get("product", "MUG")
        mug["price"] = 9999
        self.app.store.put("product", mug)
        self.assertEqual(self.cut(id, 1, 500)["refund"], 541)

    def test_imported_with_return(self):
        id = self.imported("shipped", ("sale", "MUG", 3, 1000, 0), ("return", "MUG", 1, 1000, 0))
        mug = self.app.store.get("product", "MUG")
        mug["tax_bp"] = 0
        self.app.store.put("product", mug)
        self.assertEqual(self.cut(id, 1, 500)["refund"], 500)
        self.assertEqual((self.get(id)["total"], points(self.app, "C-7")), (1500, 0))
        self.fails("not_reducible", self.cut, id, 2, 100)

    def test_twice(self):
        self.twice(reduce_line, self.app, self.order(("MUG", 1), upto="paid"), 1, 100)

    def test_status_for_clients(self):
        self.assertEqual(CODES["not_reducible"], 409)
