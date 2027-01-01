The owner wants to see how each day went.

Add `daily_sales(app)` to `depot/reports.py`. It gives a list with one dict for each day that had paid orders, oldest day first:

`{"date": "2025-10-09", "orders": 3, "units": 7, "net": 8120}`

- An order counts on the day it was paid.
- Only sales count. `units` is the number of products sold, and `net` is what they brought in without tax. Things that came back count against both.
