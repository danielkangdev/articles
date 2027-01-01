Customers change their minds before they pay.

Add `change_quantity(app, order_id, line, qty, request_id)` to `depot/orders.py`. `line` is the number of the line in the order and `qty` is the new quantity.

- Only orders that are placed and not paid can change. Otherwise the answer is a `DepotError` with the new code `not_changeable`.
- The customer keeps the unit price they saw when they ordered, even if the product costs something else today.
- The units reserved for the order follow the new quantity. If there isn't enough, nothing changes and the answer is `out_of_stock`.
- A quantity below 1 is a `bad_request`.
- There is a new event, `order.changed`, with `order_id` and `total`.

It gives back `{"order_id": ..., "total": ...}` with the new total.
