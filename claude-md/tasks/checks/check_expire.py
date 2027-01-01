from depot.customers import add_customer
from depot.jobs import expire_unpaid
from depot.orders import hold_order
from depot.picking import open_lists, print_list

from .base import Case

DAY = 86400


class Expire(Case):
    def test_frees_units(self):
        id = self.order(("MUG", 2), ("GIFT", 1))
        self.app.clock.advance(DAY + 1)
        self.assertEqual(expire_unpaid(self.app, DAY), [id])
        self.assertEqual(self.get(id)["status"], "void")
        self.assertEqual((self.shelf("MUG"), self.shelf("TEA")), ((50, 0), (100, 0)))
        self.assertEqual([(e["order_id"], e["reason"]) for e in self.app.events.named("order.voided")], [(id, "expired")])

    def test_only_when_older(self):
        self.order(("MUG", 1))
        self.app.clock.advance(DAY)
        self.assertEqual(expire_unpaid(self.app, DAY), [])

    def test_leaves_the_others(self):
        self.order(("MUG", 1), upto="paid")
        self.order(("MUG", 1), upto="shipped")
        self.app.clock.advance(DAY + 1)
        self.order(("MUG", 1))
        before = self.world()
        self.assertEqual(expire_unpaid(self.app, DAY), [])
        self.assertEqual(self.world(), before)

    def test_second_run_does_nothing(self):
        ids = [self.order(("MUG", 1)), self.order(("TEA", 1))]
        self.app.clock.advance(DAY + 1)
        self.assertEqual(expire_unpaid(self.app, DAY), ids)
        before = self.world()
        self.assertEqual(expire_unpaid(self.app, DAY), [])
        self.assertEqual(self.world(), before)

    def test_imported_leaves_stock_alone(self):
        self.order(("MUG", 5))
        id = self.imported("placed", ("sale", "MUG", 2, 1000, 0))
        self.app.clock.advance(10)
        self.assertIn(id, expire_unpaid(self.app, 5))
        self.assertEqual(self.shelf("MUG"), (50, 0))

    def test_test_customers_too(self):
        id = self.order(("MUG", 1), customer="T-1")
        self.app.clock.advance(DAY + 1)
        self.assertEqual(expire_unpaid(self.app, DAY), [id])

    def test_wholesale_waits(self):
        add_customer(self.app, "W-1", "Cafe", terms="invoice")
        add_customer(self.app, "C-2", "Sam")
        self.order(("MUG", 1), customer="W-1")
        id = self.order(("MUG", 1), customer="C-2")
        self.app.clock.advance(DAY + 1)
        self.assertEqual(expire_unpaid(self.app, DAY), [id])

    def test_hold(self):
        id = self.order(("MUG", 1))
        hold_order(self.app, id)
        self.app.clock.advance(DAY + 1)
        self.assertEqual(expire_unpaid(self.app, DAY), [])
        self.assertEqual(self.get(id)["status"], "placed")

    def test_pick_list(self):
        print_list(self.app, self.order(("MUG", 1)))
        self.app.clock.advance(DAY + 1)
        expire_unpaid(self.app, DAY)
        self.assertEqual(open_lists(self.app, "main"), [])

    def test_labels(self):
        self.order(("GIFT", 1))
        self.app.clock.advance(DAY + 1)
        expire_unpaid(self.app, DAY)
        self.labels_right()
