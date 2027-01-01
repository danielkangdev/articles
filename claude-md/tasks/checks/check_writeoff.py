from depot.stock import write_off

from .base import Case, set_counting


class WriteOff(Case):
    def off(self, sku, qty, warehouse="main"):
        return write_off(self.app, warehouse, sku, qty, "broken", request_id=self.rid())

    def test_leaves_the_stock(self):
        self.assertEqual(self.off("MUG", 3), {"written_off": {"MUG": 3}})
        self.assertEqual(self.shelf("MUG"), (47, 0))
        self.assertEqual([(e["warehouse"], e["sku"], e["qty"], e["reason"]) for e in self.app.events.named("stock.written_off")],
                         [("main", "MUG", 3, "broken")])

    def test_reserved_stays(self):
        self.order(("MUG", 48))
        self.fails("out_of_stock", self.off, "MUG", 3)
        self.off("MUG", 2)
        self.assertEqual(self.shelf("MUG"), (48, 48))

    def test_bundle(self):
        self.assertEqual(self.off("GIFT", 2), {"written_off": {"MUG": 2, "TEA": 4}})
        self.assertEqual((self.shelf("MUG"), self.shelf("TEA"), self.shelf("GIFT")), ((48, 0), (96, 0), (0, 0)))
        self.assertEqual(len(self.app.events.named("stock.written_off")), 2)

    def test_bundle_all_or_nothing(self):
        self.order(("TEA", 99))
        self.fails("out_of_stock", self.off, "GIFT", 1)

    def test_not_while_counting(self):
        set_counting(self.app, "main", True)
        self.fails("counting", self.off, "MUG", 1)

    def test_labels(self):
        self.off("GIFT", 1)
        self.off("PEN", 1)
        self.labels_right()

    def test_typed_sku(self):
        self.assertEqual(self.off(" mug", 1), {"written_off": {"MUG": 1}})

    def test_bad_quantity(self):
        self.fails("bad_request", self.off, "MUG", 0)
        self.fails("bad_request", self.off, "MUG", -1)

    def test_twice(self):
        self.twice(write_off, self.app, "main", "MUG", 1, "broken")
