Customers place an order, forget something, and place another one. They want one parcel.

Add `merge_orders(app, order_id, other_id, request_id)` to `depot/orders.py`. The lines of the other order move to the end of the first one, and the other order becomes void.

- They have to be two different orders, both placed and not paid, of the same customer and in the same warehouse. An order from the old system can't be merged with a new one. Otherwise the answer is a `DepotError` with the new code `not_mergeable`.
- The lines keep their prices and get new numbers.
- The event for the void order is `order.voided` with the reason `merged`. There is a new event for the other one, `order.merged`, with `order_id` and `total`.

It gives back `{"order_id": ..., "total": ...}` for the order that is left.
