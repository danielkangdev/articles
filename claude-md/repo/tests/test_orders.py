import unittest

from depot.errors import DepotError
from depot.orders import cancel_order, pay_order, place_order
from depot.reports import customer_spend
from depot.stock import available, row

from .helpers import order, shop


class Orders(unittest.TestCase):
    def setUp(self):
        self.app = shop()

    def test_place_reserves_and_prices(self):
        id = order(self.app, ("mug", 2), ("TEA", 1))
        saved = self.app.store.get("order", id)
        self.assertEqual(saved["total"], 2500 + 206 + 499)
        self.assertEqual(available(self.app, "main", "MUG"), 48)

    def test_bundle_takes_components(self):
        order(self.app, ("GIFT", 3), upto="shipped")
        self.assertEqual(row(self.app, "main", "TEA")["on_hand"], 94)

    def test_same_request_twice(self):
        first = place_order(self.app, "C-1", [{"sku": "MUG", "qty": 1}], "main", request_id="a")
        self.assertEqual(place_order(self.app, "C-1", [{"sku": "MUG", "qty": 1}], "main", request_id="a"), first)
        self.assertEqual(len(self.app.events.named("order.placed")), 1)

    def test_out_of_stock_changes_nothing(self):
        with self.assertRaises(DepotError) as e:
            order(self.app, ("TEA", 5), ("MUG", 51))
        self.assertEqual(e.exception.code, "out_of_stock")
        self.assertEqual(available(self.app, "main", "TEA"), 100)

    def test_cancel(self):
        id = order(self.app, ("MUG", 2), upto="paid")
        cancel_order(self.app, id, request_id="c")
        self.assertEqual(available(self.app, "main", "MUG"), 50)
        with self.assertRaises(DepotError):
            pay_order(self.app, id, request_id="p2")

    def test_customer_spend(self):
        order(self.app, ("TEA", 2), upto="paid")
        order(self.app, ("TEA", 2), upto="paid", customer="T-9")
        self.assertEqual(customer_spend(self.app), {"C-1": 998})


if __name__ == "__main__":
    unittest.main()
