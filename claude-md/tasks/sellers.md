Sales wants to know what sells well.

Add `best_sellers(app, first, last)` to `depot/reports.py`. `first` and `last` are days such as `"2025-10-09"`, and both belong to the period. It gives a list with one dict for each product that was sold in orders paid in that period:

`{"sku": "MUG", "units": 12, "net": 15000}`

- `units` is the number of units sold, and `net` is what they brought in without tax. Things that came back count against both.
- Most units first. With the same number, the SKU decides, from A to Z.
- A bundle is one product here.
- Products with no units left are not in the list.
