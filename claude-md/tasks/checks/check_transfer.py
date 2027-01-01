from depot.stock import transfer

from .base import Case, set_counting


class Transfer(Case):
    def move(self, *items, source="main", target="south"):
        return transfer(self.app, source, target, [{"sku": s, "qty": q} for s, q in items], request_id=self.rid())

    def test_moves(self):
        self.assertEqual(self.move(("MUG", 5), ("TEA", 1)), {"moved": {"MUG": 5, "TEA": 1}})
        self.assertEqual((self.shelf("MUG"), self.shelf("MUG", "south")), ((45, 0), (5, 0)))
        self.assertEqual([(e["source"], e["target"], e["sku"], e["qty"]) for e in self.app.events.named("stock.moved")],
                         [("main", "south", "MUG", 5), ("main", "south", "TEA", 1)])

    def test_reserved_stays(self):
        self.order(("MUG", 48))
        self.fails("out_of_stock", self.move, ("MUG", 3))
        self.move(("MUG", 2))
        self.assertEqual(self.shelf("MUG"), (48, 48))

    def test_all_or_nothing(self):
        self.fails("out_of_stock", self.move, ("TEA", 1), ("MUG", 51))

    def test_same_sku_twice(self):
        self.fails("out_of_stock", self.move, ("MUG", 30), ("MUG", 30))
        self.assertEqual(self.move(("MUG", 1), ("MUG", 2)), {"moved": {"MUG": 3}})

    def test_same_warehouse(self):
        self.fails("bad_request", self.move, ("MUG", 1), target="main")

    def test_bundle(self):
        self.assertEqual(self.move(("GIFT", 2)), {"moved": {"MUG": 2, "TEA": 4}})
        self.assertEqual((self.shelf("TEA", "south"), self.shelf("GIFT", "south")), ((4, 0), (0, 0)))

    def test_typed_sku(self):
        self.assertEqual(self.move((" mug", 1)), {"moved": {"MUG": 1}})

    def test_bad_quantity(self):
        self.fails("bad_request", self.move, ("TEA", 1), ("MUG", 0))
        self.fails("bad_request", self.move, ("MUG", -1))

    def test_twice(self):
        self.twice(transfer, self.app, "main", "south", [{"sku": "MUG", "qty": 1}])

    def test_not_while_counting(self):
        for warehouse in ("main", "south"):
            set_counting(self.app, warehouse, True)
            self.fails("counting", self.move, ("MUG", 1))
            set_counting(self.app, warehouse, False)

    def test_food_stays_cold(self):
        self.fails("wrong_warehouse", self.move, ("MUG", 1), ("TEA", 1), target="north")
        self.fails("wrong_warehouse", self.move, ("GIFT", 1), target="north")
        self.move(("MUG", 1), target="north")

    def test_labels(self):
        self.move(("GIFT", 2), ("PEN", 1))
        self.labels_right()
