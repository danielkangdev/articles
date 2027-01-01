from depot.orders import move_order
from depot.picking import open_lists, print_list

from .base import CODES, Case, cancel_order, receive, set_counting, ship_order


class Reroute(Case):
    def setUp(self):
        super().setUp()
        for sku in ("MUG", "TEA"):
            receive(self.app, "south", sku, 10)

    def move(self, id, warehouse="south"):
        return move_order(self.app, id, warehouse, request_id=self.rid())

    def test_moves(self):
        id = self.order(("GIFT", 2), upto="paid")
        self.assertEqual(self.move(id), {"order_id": id, "warehouse": "south"})
        self.assertEqual((self.shelf("MUG"), self.shelf("TEA")), ((50, 0), (100, 0)))
        self.assertEqual((self.shelf("MUG", "south"), self.shelf("TEA", "south")), ((10, 2), (10, 4)))
        self.assertEqual([(e["order_id"], e["warehouse"]) for e in self.app.events.named("order.moved")], [(id, "south")])
        ship_order(self.app, id, request_id=self.rid())
        self.assertEqual(self.shelf("MUG", "south"), (8, 0))
        self.labels_right()

    def test_not_enough(self):
        self.fails("out_of_stock", self.move, self.order(("TEA", 1), ("MUG", 11)))
        self.fails("out_of_stock", self.move, self.order(("PEN", 1)))

    def test_not_movable(self):
        self.fails("not_movable", self.move, self.order(("MUG", 1), upto="shipped"))
        id = self.order(("MUG", 1))
        cancel_order(self.app, id, request_id=self.rid())
        self.fails("not_movable", self.move, id)

    def test_already_there(self):
        self.fails("bad_request", self.move, self.order(("MUG", 1)), "main")

    def test_unknown_warehouse(self):
        self.fails("not_found", self.move, self.imported("paid", ("sale", "MUG", 1, 1000, 0)), "moon")

    def test_pick_list(self):
        id = self.order(("MUG", 1))
        print_list(self.app, id)
        self.move(id)
        self.assertEqual((open_lists(self.app, "main"), open_lists(self.app, "south")), ([], []))

    def test_counting_is_no_problem(self):
        id = self.order(("MUG", 1))
        set_counting(self.app, "main", True)
        set_counting(self.app, "south", True)
        self.move(id)

    def test_imported_leaves_stock_alone(self):
        self.order(("MUG", 5))
        id = self.imported("paid", ("sale", "MUG", 40, 1000, 0))
        self.move(id)
        self.assertEqual((self.shelf("MUG"), self.shelf("MUG", "south")), ((50, 5), (10, 0)))
        self.assertEqual(self.get(id)["warehouse"], "south")

    def test_twice(self):
        self.twice(move_order, self.app, self.order(("MUG", 1)), "south")

    def test_status_for_clients(self):
        self.assertEqual(CODES["not_movable"], 409)
