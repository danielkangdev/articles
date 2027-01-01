from depot.orders import return_items
from depot.loyalty import points
from depot.reports import customer_spend

from .base import CODES, Case, cancel_order, set_counting


class Returns(Case):
    def back(self, id, *items):
        return return_items(self.app, id, [{"sku": s, "qty": q} for s, q in items], request_id=self.rid())

    def test_refund_and_shelf(self):
        id = self.order(("MUG", 2), ("TEA", 3), upto="shipped")
        self.assertEqual(self.back(id, ("MUG", 1), ("TEA", 1)), {"order_id": id, "refund": 1353 + 499})
        self.assertEqual((self.shelf("MUG"), self.shelf("TEA")), ((49, 0), (97, 0)))          # food is not put back

    def test_spend_goes_down(self):
        id = self.order(("MUG", 2), upto="shipped")
        self.back(id, ("MUG", 1))
        self.assertEqual(customer_spend(self.app), {"C-1": 1353})

    def test_piece_by_piece_adds_up(self):
        id = self.order(("PEN", 7), upto="shipped")
        paid = self.get(id)["total"]
        self.assertEqual(sum(self.back(id, ("PEN", 1))["refund"] for _ in range(7)), paid)
        self.assertEqual(customer_spend(self.app).get("C-1", 0), 0)

    def test_not_more_than_bought(self):
        id = self.order(("MUG", 2), ("TEA", 1), upto="shipped")
        self.fails("not_returnable", self.back, id, ("TEA", 1), ("MUG", 3))
        self.fails("not_returnable", self.back, id, ("PEN", 1))
        self.back(id, ("MUG", 1))
        self.fails("not_returnable", self.back, id, ("MUG", 2))

    def test_same_sku_twice_in_one_return(self):
        id = self.order(("MUG", 2), upto="shipped")
        self.fails("not_returnable", self.back, id, ("MUG", 1), ("MUG", 2))

    def test_same_sku_on_two_lines(self):
        id = self.order(("MUG", 1), ("MUG", 2), upto="shipped")
        paid = self.get(id)["total"]
        self.assertEqual(self.back(id, ("MUG", 3))["refund"], paid)

    def test_bad_quantity(self):
        id = self.order(("MUG", 2), upto="shipped")
        self.fails("bad_request", self.back, id, ("MUG", 0))
        self.fails("bad_request", self.back, id, ("MUG", -1))

    def test_only_shipped(self):
        for upto in ("placed", "paid"):
            self.fails("not_returnable", self.back, self.order(("MUG", 1), upto=upto), ("MUG", 1))
        id = self.order(("MUG", 1))
        cancel_order(self.app, id, request_id=self.rid())
        self.fails("not_returnable", self.back, id, ("MUG", 1))

    def test_bundle(self):
        id = self.order(("GIFT", 2), upto="shipped")
        self.back(id, ("GIFT", 1))
        self.assertEqual((self.shelf("MUG"), self.shelf("TEA")), ((49, 0), (96, 0)))
        self.assertEqual(self.shelf("GIFT"), (0, 0))

    def test_points_go_down(self):
        id = self.order(("PEN", 7), upto="shipped")
        self.assertEqual(points(self.app, "C-1"), 23)
        for left in (19, 16, 13):
            self.back(id, ("PEN", 1))
            self.assertEqual(points(self.app, "C-1"), left)

    def test_not_while_counting(self):
        id = self.order(("MUG", 1), upto="shipped")
        set_counting(self.app, "main", True)
        self.fails("counting", self.back, id, ("MUG", 1))

    def test_labels(self):
        self.back(self.order(("GIFT", 2), ("PEN", 1), upto="shipped"), ("GIFT", 1), ("PEN", 1))
        self.labels_right()

    def test_gift_card(self):
        id = self.order(("CARD", 1), ("MUG", 1), upto="shipped")
        self.fails("not_returnable", self.back, id, ("CARD", 1))

    def test_imported_leaves_stock_alone(self):
        id = self.imported("shipped", ("sale", "MUG", 3, 1000, 0), ("return", "MUG", 1, 1000, 0))
        self.fails("not_returnable", self.back, id, ("MUG", 3))
        self.assertEqual(self.back(id, ("MUG", 2))["refund"], 2000)
        self.assertEqual(self.shelf("MUG"), (50, 0))

    def test_typed_sku(self):
        id = self.order(("MUG", 1), upto="shipped")
        self.assertEqual(self.back(id, (" mug ", 1))["refund"], 1353)

    def test_twice(self):
        id = self.order(("MUG", 2), upto="shipped")
        self.twice(return_items, self.app, id, [{"sku": "MUG", "qty": 1}])
        self.assertEqual([(e["order_id"], e["refund"]) for e in self.app.events.named("order.returned")], [(id, 1353)])

    def test_status_for_clients(self):
        self.assertEqual(CODES["not_returnable"], 409)
