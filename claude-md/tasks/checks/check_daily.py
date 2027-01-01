from depot.reports import daily_sales

from .base import Case, cancel_order, pay_order, place_order

NOON = 1_760_029_200       # 9 October 2025, 12:00 at the warehouse
HOUR = 3600


class Daily(Case):
    def at(self, hours):
        """Move the clock to this many hours after noon on 9 October."""
        self.app.clock.advance(NOON + hours * HOUR - self.app.clock.now())

    def test_adds_up_without_tax(self):
        self.at(0)
        self.order(("MUG", 2), ("TEA", 1), upto="paid")
        self.order(("TEA", 3), upto="shipped")
        self.assertEqual(daily_sales(self.app), [{"date": "2025-10-09", "orders": 2, "units": 6, "net": 2500 + 4 * 499}])

    def test_night_shift(self):
        self.at(15.5)
        self.order(("TEA", 1), upto="paid")
        self.at(16.5)
        self.order(("TEA", 2), upto="paid")
        self.assertEqual([(d["date"], d["units"]) for d in daily_sales(self.app)], [("2025-10-09", 1), ("2025-10-10", 2)])

    def test_day_of_payment(self):
        self.at(0)
        id = self.order(("TEA", 1))
        self.assertEqual(daily_sales(self.app), [])
        self.at(48)
        pay_order(self.app, id, request_id=self.rid())
        self.assertEqual([d["date"] for d in daily_sales(self.app)], ["2025-10-11"])

    def test_oldest_first(self):
        self.at(48)
        self.order(("TEA", 1), upto="paid")
        self.at(0)
        self.order(("TEA", 1), upto="paid")
        self.assertEqual([d["date"] for d in daily_sales(self.app)], ["2025-10-09", "2025-10-11"])

    def test_leaves_out_test_customers(self):
        self.at(0)
        self.order(("TEA", 1), upto="paid", customer="T-1")
        self.assertEqual(daily_sales(self.app), [])

    def test_leaves_out_void(self):
        self.at(0)
        cancel_order(self.app, self.order(("TEA", 1), upto="paid"), request_id=self.rid())
        self.assertEqual(daily_sales(self.app), [])

    def test_returns_count_against(self):
        self.at(0)
        self.imported("shipped", ("sale", "MUG", 3, 1000, 240), ("return", "MUG", 1, 1000, 80))
        self.assertEqual(daily_sales(self.app), [{"date": "2025-10-09", "orders": 1, "units": 2, "net": 2000}])

    def test_gift_cards_are_not_sales(self):
        self.at(0)
        self.order(("CARD", 1), ("TEA", 2), upto="paid")
        self.order(("CARD", 2), upto="paid")
        self.assertEqual(daily_sales(self.app), [{"date": "2025-10-09", "orders": 1, "units": 2, "net": 998}])

    def test_samples_are_not_sold(self):
        self.at(0)
        id = place_order(self.app, "C-1", [{"sku": "TEA", "qty": 2}, {"sku": "PEN", "qty": 1, "sample": True}], "main",
                         request_id=self.rid())["order_id"]
        pay_order(self.app, id, request_id=self.rid())
        self.assertEqual(daily_sales(self.app), [{"date": "2025-10-09", "orders": 1, "units": 2, "net": 998}])
