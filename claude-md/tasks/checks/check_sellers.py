from depot.reports import best_sellers

from .base import Case, cancel_order, pay_order, place_order

NOON = 1_760_029_200       # 9 October 2025, 12:00 at the warehouse
HOUR = 3600


class Sellers(Case):
    def at(self, hours):
        self.app.clock.advance(NOON + hours * HOUR - self.app.clock.now())

    def all(self):
        return best_sellers(self.app, "2025-01-01", "2026-12-31")

    def test_order_of_the_list(self):
        self.at(0)
        self.order(("PEN", 2), ("TEA", 3), upto="paid")
        self.order(("MUG", 2), ("TEA", 1), upto="shipped")
        self.assertEqual(self.all(), [{"sku": "TEA", "units": 4, "net": 1996}, {"sku": "MUG", "units": 2, "net": 2500},
                                      {"sku": "PEN", "units": 2, "net": 666}])

    def test_both_days_belong(self):
        for day in range(4):
            self.at(24 * day)
            self.order(("TEA", 1), upto="paid")
        self.assertEqual(best_sellers(self.app, "2025-10-10", "2025-10-11")[0]["units"], 2)

    def test_night_shift(self):
        self.at(15.5)
        self.order(("TEA", 1), upto="paid")
        self.at(16.5)
        self.order(("TEA", 4), upto="paid")
        self.assertEqual(best_sellers(self.app, "2025-10-09", "2025-10-09"), [{"sku": "TEA", "units": 1, "net": 499}])

    def test_day_of_payment(self):
        self.at(0)
        id = self.order(("TEA", 1))
        self.assertEqual(self.all(), [])
        self.at(48)
        pay_order(self.app, id, request_id=self.rid())
        self.assertEqual(best_sellers(self.app, "2025-10-09", "2025-10-10"), [])
        self.assertEqual(len(self.all()), 1)

    def test_bundle_is_one_product(self):
        self.at(0)
        self.order(("GIFT", 2), upto="paid")
        self.assertEqual(self.all(), [{"sku": "GIFT", "units": 2, "net": 4200}])

    def test_leaves_out(self):
        self.at(0)
        self.order(("TEA", 1), upto="paid", customer="T-1")
        cancel_order(self.app, self.order(("TEA", 1), upto="paid"), request_id=self.rid())
        self.assertEqual(self.all(), [])

    def test_gift_cards(self):
        self.at(0)
        self.order(("CARD", 3), ("TEA", 1), upto="paid")
        self.assertEqual([r["sku"] for r in self.all()], ["TEA"])

    def test_samples(self):
        self.at(0)
        id = place_order(self.app, "C-1", [{"sku": "TEA", "qty": 2}, {"sku": "TEA", "qty": 1, "sample": True},
                                           {"sku": "PEN", "qty": 1, "sample": True}], "main", request_id=self.rid())["order_id"]
        pay_order(self.app, id, request_id=self.rid())
        self.assertEqual(self.all(), [{"sku": "TEA", "units": 2, "net": 998}])

    def test_returns(self):
        self.at(0)
        self.imported("shipped", ("sale", "MUG", 3, 1000, 240), ("return", "MUG", 1, 1000, 80),
                      ("sale", "PEN", 1, 300, 0), ("return", "PEN", 1, 300, 0))
        self.assertEqual(self.all(), [{"sku": "MUG", "units": 2, "net": 2000}])
