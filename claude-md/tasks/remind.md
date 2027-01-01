Some people forget to pay. A friendly mail helps.

Add `send_reminders(app, after)` in a new file, `depot/jobs.py`. The scheduler will run it every hour. The mail program listens to our events.

- An order that has waited for its payment for more than `after` seconds gets a reminder: a new event, `reminder.sent`, with `order_id`.
- Nobody gets two reminders for the same order.
- Orders that shouldn't get such a mail are left alone.
- It gives back the ids of the orders that got a reminder now, in order.
