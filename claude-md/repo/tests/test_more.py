import unittest

from depot import export, loyalty, picking
from depot.customers import add_customer
from depot.errors import DepotError
from depot.invoices import send_invoice
from depot.orders import cancel_order
from depot.stock import receive
from depot.suppliers import add_supplier, to_order
from depot.warehouses import add_warehouse, set_counting

from .helpers import order, shop


class More(unittest.TestCase):
    def setUp(self):
        self.app = shop()

    def code(self, call, *args, **kwargs):
        with self.assertRaises(DepotError) as e:
            call(*args, **kwargs)
        return e.exception.code

    def test_points(self):
        id = order(self.app, ("MUG", 2), upto="paid")
        self.assertEqual(loyalty.points(self.app, "C-1"), 25)
        cancel_order(self.app, id, request_id="c")
        self.assertEqual(loyalty.points(self.app, "C-1"), 0)

    def test_pick_list(self):
        id = order(self.app, ("GIFT", 2))
        self.assertEqual(picking.print_list(self.app, id), [["MUG", 2], ["TEA", 4]])
        cancel_order(self.app, id, request_id="c")
        self.assertEqual(picking.open_lists(self.app, "main"), [])

    def test_counting(self):
        set_counting(self.app, "main", True)
        self.assertEqual(self.code(receive, self.app, "main", "MUG", 1), "counting")

    def test_food_needs_cold(self):
        add_warehouse(self.app, "north")
        self.assertEqual(self.code(receive, self.app, "north", "TEA", 1), "wrong_warehouse")

    def test_invoice(self):
        add_customer(self.app, "W-1", "Cafe", terms="invoice")
        order(self.app, ("TEA", 10), customer="W-1")
        self.assertEqual(send_invoice(self.app, "W-1"), "I00001")
        self.assertIsNone(send_invoice(self.app, "W-1"))

    def test_to_order(self):
        add_supplier(self.app, "S-1", "Potter", ["mug"], 5)
        self.assertEqual(to_order(self.app, "main", {"MUG": 60}), {"S-1": {"MUG": 10}})

    def test_export(self):
        order(self.app, ("TEA", 1))
        self.assertEqual(export.orders_csv(self.app).splitlines()[1], "O00001,placed,TEA,sale,1,0,0,499")
