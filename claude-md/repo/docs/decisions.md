# Decisions about the code

Why some things are the way they are. New ones go at the end.

**1. Whole cents.** Amounts are integers in cents and rates are basis points. We lost four days to float totals in the first version. Rounding is half to even and happens on each line, because the tax office checks lines and not totals.

**2. Shared amounts add up.** When one amount is spread over lines or units, the parts must add up to it exactly. `money.split` does this.

**3. Copies.** The store hands out copies and checks versions. Read, change, put. If a check fails, nothing may have been saved yet, so do all checks before the first put.

**4. Events after saving.** Other teams rebuild their data from the event log. There is one event for each change, sent after the change is saved. A repeated request or a run that changes nothing sends no event.

**5. Everything can arrive twice.** A public function that changes something takes a `request_id` and uses `once`. Jobs started by the scheduler have no request, so they must be harmless when run twice.

**6. Void orders stay.** We never delete an order. A void order is kept for the auditors and is ignored everywhere else.

**7. Bundles.** A bundle is sold as one product and has no stock of its own. Only its components are on the shelf. `catalog.components` works out what they are.

**8. SKUs.** People type them in lower case and with spaces. `catalog.normal` cleans them.
