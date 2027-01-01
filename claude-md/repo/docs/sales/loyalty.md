# Points

A customer gets one point for each full dollar of an order, without tax, when it is paid. 500 points are worth a mug.

Points follow the order. When an order becomes worth less after it was paid, the points go down with it, or people would buy, collect and send back. We always look at what the whole order is worth now and never add up small steps, because of the rounding. `loyalty.settle` does the sum.

Orders from the old system gave points over there.
