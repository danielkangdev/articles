from depot.orders import place_order

from .base import Case


class Discount(Case):
    def place(self, discount, *lines):
        return place_order(self.app, "C-1", [{"sku": s, "qty": q} for s, q in lines], "main",
                           discount=discount, request_id=self.rid())

    def test_without(self):
        saved = self.get(self.order(("MUG", 2)))
        self.assertEqual((saved["total"], saved["discount"], saved["lines"][0]["discount"]), (2706, 0, 0))

    def test_tax_after_discount(self):
        made = self.place(500, ("MUG", 2))
        saved = self.get(made["order_id"])
        self.assertEqual((saved["lines"][0]["tax"], saved["total"], made["total"]), (165, 2165, 2165))
        self.assertEqual(self.app.events.named("order.placed")[0]["total"], 2165)

    def test_shares(self):
        saved = self.get(self.place(1000, ("MUG", 3), ("TEA", 1))["order_id"])
        self.assertEqual([l["discount"] for l in saved["lines"]], [883, 117])
        self.assertEqual(saved["discount"], 1000)

    def test_shares_add_up(self):
        for amount in (1, 100, 101, 500):
            saved = self.get(self.place(amount, ("PEN", 1), ("PEN", 1), ("PEN", 1))["order_id"])
            shares = [l["discount"] for l in saved["lines"]]
            self.assertEqual(sum(shares), amount)
            self.assertLessEqual(max(shares) - min(shares), 1)
            self.assertEqual(saved["total"], sum(l["total"] for l in saved["lines"]))

    def test_books_and_gift_cards_keep_their_price(self):
        for fixed in ("COOK", "CARD"):
            saved = self.get(self.place(500, (fixed, 1), ("MUG", 1), ("TEA", 1))["order_id"])
            self.assertEqual([l["discount"] for l in saved["lines"]], [0, 357, 143])
            self.fails("bad_request", self.place, 1750, (fixed, 1), ("MUG", 1), ("TEA", 1))
            self.fails("bad_request", self.place, 1, (fixed, 1))

    def test_samples_have_no_share(self):
        def place(discount):
            return place_order(self.app, "C-1", [{"sku": "MUG", "qty": 1}, {"sku": "TEA", "qty": 1, "sample": True}], "main",
                               discount=discount, request_id=self.rid())
        self.assertEqual([l["discount"] for l in self.get(place(500)["order_id"])["lines"]], [500, 0])
        self.fails("bad_request", place, 1251)

    def test_everything_off(self):
        self.assertEqual(self.place(2500, ("MUG", 2))["total"], 0)

    def test_limits(self):
        self.fails("bad_request", self.place, 2501, ("MUG", 2))
        self.fails("bad_request", self.place, -1, ("MUG", 2))

    def test_twice(self):
        self.twice(place_order, self.app, "C-1", [{"sku": "MUG", "qty": 1}], "main", discount=50)
