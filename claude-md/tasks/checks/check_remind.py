from depot.customers import add_customer
from depot.jobs import send_reminders
from depot.orders import hold_order

from .base import Case, cancel_order

DAY = 86400


class Remind(Case):
    def sent(self):
        return [e["order_id"] for e in self.app.events.named("reminder.sent")]

    def test_reminds(self):
        ids = [self.order(("MUG", 1)), self.order(("TEA", 1), customer="C-2")]
        self.app.clock.advance(DAY + 1)
        self.assertEqual(send_reminders(self.app, DAY), ids)
        self.assertEqual(self.sent(), ids)
        self.assertEqual(self.get(ids[0])["status"], "placed")

    def test_only_when_older(self):
        self.order(("MUG", 1))
        self.app.clock.advance(DAY)
        self.assertEqual(send_reminders(self.app, DAY), [])

    def test_once_for_each_order(self):
        first = self.order(("MUG", 1))
        self.app.clock.advance(DAY + 1)
        send_reminders(self.app, DAY)
        before = self.world()
        self.assertEqual(send_reminders(self.app, DAY), [])
        self.assertEqual(self.world(), before)
        second = self.order(("MUG", 1))
        self.app.clock.advance(DAY + 1)
        self.assertEqual(send_reminders(self.app, DAY), [second])
        self.assertEqual(self.sent(), [first, second])

    def test_not_when_paid_or_void(self):
        self.order(("MUG", 1), upto="paid")
        self.order(("MUG", 1), upto="shipped")
        cancel_order(self.app, self.order(("MUG", 1)), request_id=self.rid())
        self.app.clock.advance(DAY + 1)
        self.assertEqual(send_reminders(self.app, DAY), [])

    def test_wholesale(self):
        add_customer(self.app, "W-1", "Cafe", terms="invoice")
        add_customer(self.app, "C-2", "Sam")
        self.order(("MUG", 1), customer="W-1")
        id = self.order(("MUG", 1), customer="C-2")
        self.app.clock.advance(DAY + 1)
        self.assertEqual(send_reminders(self.app, DAY), [id])

    def test_hold(self):
        id = self.order(("MUG", 1))
        hold_order(self.app, id)
        self.app.clock.advance(DAY + 1)
        self.assertEqual(send_reminders(self.app, DAY), [])
        hold_order(self.app, id, False)
        self.assertEqual(send_reminders(self.app, DAY), [id])

    def test_can_still_be_paid(self):
        from .base import pay_order
        id = self.order(("MUG", 1))
        self.app.clock.advance(DAY + 1)
        send_reminders(self.app, DAY)
        pay_order(self.app, id, request_id=self.rid())
        self.assertEqual(self.get(id)["status"], "paid")
