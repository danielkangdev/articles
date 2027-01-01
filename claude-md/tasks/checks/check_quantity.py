from depot.orders import change_quantity
from depot.picking import open_lists, print_list

from .base import CODES, Case, cancel_order, place_order


class Quantity(Case):
    def change(self, id, line, qty):
        return change_quantity(self.app, id, line, qty, request_id=self.rid())

    def test_up_and_down(self):
        id = self.order(("TEA", 1), ("MUG", 2))
        self.assertEqual(self.change(id, 2, 3), {"order_id": id, "total": 499 + 3750 + 309})
        self.assertEqual(self.shelf("MUG"), (50, 3))
        self.change(id, 2, 1)
        self.assertEqual(self.shelf("MUG"), (50, 1))
        saved = self.get(id)
        self.assertEqual((saved["total"], saved["lines"][1]["qty"], saved["lines"][1]["tax"]), (499 + 1353, 1, 103))

    def test_keeps_the_price(self):
        id = self.order(("MUG", 1))
        mug = self.app.store.get("product", "MUG")
        mug["price"] = 9999
        self.app.store.put("product", mug)
        self.assertEqual(self.change(id, 1, 2)["total"], 2706)
        self.assertEqual(self.get(id)["lines"][0]["unit_price"], 1250)

    def test_own_units_count(self):
        id = self.order(("MUG", 40))
        self.change(id, 1, 50)
        self.assertEqual(self.shelf("MUG"), (50, 50))
        self.fails("out_of_stock", self.change, id, 1, 51)

    def test_bundle(self):
        id = self.order(("GIFT", 1))
        self.change(id, 1, 3)
        self.assertEqual((self.shelf("MUG"), self.shelf("TEA")), ((50, 3), (100, 6)))

    def test_only_unpaid(self):
        for upto in ("paid", "shipped"):
            self.fails("not_changeable", self.change, self.order(("MUG", 1), upto=upto), 1, 2)
        id = self.order(("MUG", 1))
        cancel_order(self.app, id, request_id=self.rid())
        self.fails("not_changeable", self.change, id, 1, 2)

    def test_below_one(self):
        id = self.order(("MUG", 1))
        self.fails("bad_request", self.change, id, 1, 0)
        self.fails("bad_request", self.change, id, 1, -2)

    def test_same_quantity_is_no_change(self):
        id = self.order(("MUG", 1))
        events = len(self.app.events.entries)
        self.assertEqual(self.change(id, 1, 1), {"order_id": id, "total": 1353})
        self.assertEqual(len(self.app.events.entries), events)

    def test_imported_leaves_stock_alone(self):
        id = self.imported("placed", ("sale", "MUG", 2, 1000, 0))
        self.change(id, 1, 60)
        self.assertEqual((self.shelf("MUG"), self.get(id)["lines"][0]["qty"]), ((50, 0), 60))

    def test_imported_return_line_counts_against(self):
        id = self.imported("placed", ("sale", "TEA", 3, 1000, 0), ("return", "TEA", 1, 1000, 0))
        self.assertEqual(self.change(id, 1, 4)["total"], 3000)

    def test_twice(self):
        id = self.order(("MUG", 1))
        self.twice(change_quantity, self.app, id, 1, 4)
        self.assertEqual([(e["order_id"], e["total"]) for e in self.app.events.named("order.changed")], [(id, 5412)])

    def test_limit(self):
        id = self.order(("POT", 1), ("POT", 1))
        self.fails("over_limit", self.change, id, 1, 3)
        self.change(id, 1, 2)

    def test_pick_list(self):
        id = self.order(("MUG", 1))
        print_list(self.app, id)
        self.change(id, 1, 1)
        self.assertEqual(len(open_lists(self.app, "main")), 1)
        self.change(id, 1, 2)
        self.assertEqual(open_lists(self.app, "main"), [])

    def test_sample_stays_free(self):
        id = place_order(self.app, "C-1", [{"sku": "TEA", "qty": 1}, {"sku": "PEN", "qty": 1, "sample": True}], "main",
                         request_id=self.rid())["order_id"]
        self.assertEqual(self.change(id, 2, 2)["total"], 499)

    def test_labels(self):
        id = self.order(("GIFT", 2))
        self.change(id, 1, 5)
        self.labels_right()
        self.change(id, 1, 1)
        self.labels_right()

    def test_late_repeat(self):
        id = self.order(("MUG", 1))
        change_quantity(self.app, id, 1, 4, request_id="first")
        self.change(id, 1, 2)
        change_quantity(self.app, id, 1, 4, request_id="first")
        self.assertEqual(self.get(id)["lines"][0]["qty"], 2)

    def test_status_for_clients(self):
        self.assertEqual(CODES["not_changeable"], 409)
