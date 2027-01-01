We are opening a second warehouse and need to move goods between the two.

Add `transfer(app, source, target, items, request_id)` to `depot/stock.py`. `items` looks like the lines of an order: `[{"sku": ..., "qty": ...}]`.

- Units that are reserved for an order can't be moved. If there isn't enough of something, nothing moves and the answer is `out_of_stock`.
- Moving goods to the warehouse they are already in is a `bad_request`.
- There is a new event, `stock.moved`, with `source`, `target`, `sku` and `qty`, one for each SKU that moved.

It gives back `{"moved": {sku: qty}}`, with what was taken from one shelf and put on the other.
