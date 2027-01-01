When something arrives with a scratch, people often keep it if we give them some money back.

Add `reduce_line(app, order_id, line, amount, request_id)` to `depot/orders.py`. `line` is the number of the line and `amount`, in cents and before tax, is what we take off its price now.

- The amount is added to the `discount` of the line, and tax and totals follow.
- The customer gets the difference between the old and the new total of the line, tax included.
- Only orders that are paid or shipped can be reduced, and only lines that we are free to make cheaper. A line that records a return can't be reduced either. In these cases the answer is a `DepotError` with the new code `not_reducible`.
- An amount below 1, or above what the line still costs before tax, is a `bad_request`.
- There is a new event, `order.reduced`, with `order_id` and `refund`.

It gives back `{"order_id": ..., "refund": ...}`.
