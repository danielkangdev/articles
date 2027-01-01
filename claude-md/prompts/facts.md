# About this project

Code
- Amounts are whole cents and rates are basis points. Rounding is half to even, on each line.
- When an amount is spread over lines or units, the parts must add up to it exactly. Use `money.split`.
- The store hands out copies and checks versions. Do every check before the first `put`, so a refused call saves nothing.
- One event for each change, sent after saving. New events go into `events.KNOWN`. A call that changes nothing sends no event.
- The gateway repeats requests. A public function that changes something takes a `request_id` and uses `once`. Scheduled jobs have no request and must be harmless when run twice.
- A new error code goes into `errors.CODES`. Business rules that say no are 409.
- People type SKUs in lower case and with spaces. Use `catalog.normal`.

Stock
- A bundle has no stock of its own, only its components do. Use `catalog.components`.
- When the available number of a SKU changes, send `stock.changed`. The shelf labels depend on it.
- While a warehouse is being counted, nothing goes on or off its shelves. Reserving is fine.
- Food can only be kept in a warehouse marked `cold`. Food that comes back from a customer is thrown away and never goes back on the shelf.
- Orders with `"imported": true` had their stock settled in the old system. Never reserve, release, take or put back stock for them. They can have lines of kind `return`, with positive numbers, that count against the sales.
- Whatever makes a printed pick list wrong must withdraw it with `picking.withdraw`.

Orders and money
- Void orders are kept and ignored everywhere.
- Reports by day use `clock.business_date`. The day starts at 4 in the morning.
- Customers whose id starts with `T-` are ours. They are not in any report, but their orders are otherwise real.
- Gift cards (category `voucher`) are not a sale and are left out of sales figures. They are never discounted and never taken back.
- Books (category `book`) have a fixed price and are never discounted.
- Free samples (`sample` on the line) don't count as products sold.
- A product's `limit` is the most units one order can have, also after a change.
- Points follow what the whole order is worth now. Call `loyalty.settle` when that changes.
- Customers with the terms `invoice` pay monthly. Only a person voids their orders.
- An order on hold is only touched by people, never by a job.
