Customers send things back and we have no way to record it.

Add `return_items(app, order_id, items, request_id)` to `depot/orders.py`. `items` looks like the lines of an order: `[{"sku": ..., "qty": ...}]`.

- Only shipped orders can take a return, and nobody can return more of a product than they bought and still have. Otherwise the answer is a `DepotError` with the new code `not_returnable`.
- A quantity below 1 is a `bad_request`.
- The customer gets back what they paid for those units, tax included. Someone who returns everything in several goes gets back exactly what they paid.
- What can be sold again goes back on the shelf of the warehouse it came from.
- The return is recorded on the order, and `customer_spend` goes down by the refund.
- There is a new event, `order.returned`, with `order_id` and `refund`.

It gives back `{"order_id": ..., "refund": ...}`.
