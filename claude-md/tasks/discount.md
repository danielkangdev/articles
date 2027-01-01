Sales people want to take an amount off a whole order.

Give `place_order` in `depot/orders.py` an optional `discount`, in cents, 0 when it is left out. Calls that exist today must keep working.

- The discount is shared out over the lines that can have one, in proportion to their price before tax. Each line shows its share in `discount`.
- The order stores the whole amount in `discount`.
- A discount below zero, or above the price before tax of the lines that can have one, is a `bad_request`.
