Sometimes it is better to send an order from the other warehouse.

Add `move_order(app, order_id, warehouse, request_id)` to `depot/orders.py`. The order will be sent from the new warehouse, and the units reserved for it are there from now on.

- Orders that are shipped or void can't move. The answer is a `DepotError` with the new code `not_movable`.
- An order that is already in that warehouse is a `bad_request`, and a warehouse that doesn't exist is `not_found`.
- If the new warehouse doesn't have enough, the answer is `out_of_stock` and nothing changes.
- There is a new event, `order.moved`, with `order_id` and `warehouse`.

It gives back `{"order_id": ..., "warehouse": ...}`.
