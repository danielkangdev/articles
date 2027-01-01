Things break in the warehouse and somebody has to take them off the books.

Add `write_off(app, warehouse, sku, qty, reason, request_id)` to `depot/stock.py`.

- The units leave the stock. Units that are reserved for an order can't be written off. If there isn't enough, the answer is `out_of_stock` and nothing changes.
- There is a new event, `stock.written_off`, with `warehouse`, `sku`, `qty` and `reason`, one for each SKU whose stock went down.

It gives back `{"written_off": {sku: qty}}`, with what was taken off the books.
