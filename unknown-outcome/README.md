# A timeout is not a failure

*Daniel Kang, December 2026*

Your code asks a payment provider to charge a customer. Ten seconds pass and the call times out. Did it fail?

You don't know. The request may have been lost on the way there. The charge may have gone through and the answer was lost on the way back. Or the request may still be waiting in a queue somewhere, about to arrive.

Amazon's guide to distributed systems [gives this result a name](https://aws.amazon.com/builders-library/challenges-with-distributed-systems): UNKNOWN. Most code has no place for it. There is a `try`, an `except`, and a status column that says `paid` or `failed`. The third case gets squeezed into one of the other two.

This article compares six ways of handling it, using a small payment client and a fake provider. The provider recognizes repeated requests by an idempotency key, an ID sent with each request, and forgets a key after 24 hours. There are 15 cases. They combine lost, late and unanswered requests with a worker that dies at different points, or that freezes and wakes up after another worker has taken over. The next worker picks the order up after a minute or after two days. Combinations that lead to the same events are counted once.

All six designs save the order as "sending" before they call the provider. They differ only in what they do when they don't know the outcome:

| What it does when the outcome is unknown | Charged once | Not charged | Wrong record | Charged twice |
|---|---|---|---|---|
| Marks the order as failed | 1 | 4 | 10 | 0 |
| Retries without a key | 3 | 0 | 0 | 12 |
| Retries with a key kept only in memory | 5 | 0 | 0 | 10 |
| Looks up the charge, then retries without a key | 10 | 0 | 0 | 5 |
| Retries with a saved key | 10 | 0 | 0 | 5 |
| Looks up the charge, then retries with the saved key | **14** | 0 | 0 | 1 |

The numbers count kinds of failure, not how often they happen. Most requests meet none of these faults. "Wrong record" means the customer was charged and the database says "failed".

## A key in memory disappears when you need it

A retry often comes from a different process. The first one crashed or was replaced in a deployment, and another worker finds the order later. If the key was only in memory, the new worker makes a new one, and to the provider that is a new purchase.

So the key has to be saved before the request is sent. Stripe's guide [says the same](https://docs.stripe.com/error-low-level). The alternative is a key that can be worked out again, such as the order number plus an attempt number. The attempt number matters. If a customer's card is declined and they try another card, that is a new attempt and needs a new key. An automatic retry of the same attempt must not get one.

## Looking first is not enough

"Ask whether the charge exists, and charge only if it doesn't" sounds safer than retrying. Without a key it still charged twice in five cases.

In four of them the first request was slow, not lost. The client asks, "Is there a charge for order A1?" The provider truthfully says no. The client charges again, and then the first request arrives. In the fifth, the first worker had only frozen. It woke up and sent its request after the second worker had checked.

"Not found" means "not yet, as far as I know". A lookup is a fact about the past, and the request you are worried about may still be on its way.

A key handles this, because it doesn't matter which request arrives first. Whichever comes second is recognized.

## A key is not enough either

With a saved key and no lookup, the client charged twice in five cases. In all five, a request went out two days after the first one, and the provider had forgotten the key.

Stripe keeps keys for at least 24 hours in its v1 API and may remove them after that. A longer gap is not exotic. A worker breaks on Friday evening, someone restarts it on Monday, and every order that was in progress gets a retry that looks safe and isn't.

A lookup handles this, because after two days the first charge has long since shown up.

## They cover for each other

That is why the last row does best. The key protects against requests that are still on their way, which a lookup can't see. The lookup protects against old charges, which the key no longer covers. One is weak in the first minutes and the other is weak after a day.

The one case it gets wrong is a worker that freezes just before sending and wakes up two days later. By then another worker has charged the customer, and the old key means nothing to the provider. So a worker should check how old its attempt is right before it sends, and stop if it is too old. That leaves only a very small gap.

The same worker can do damage in your own database. If the order is already marked `paid` or `failed`, a worker that wakes up late must not overwrite that. An update that only applies while the order is still "sending" prevents it.

The combination also depends on a lookup that can be trusted. If the provider's search is delayed or incomplete, "not found" after two days proves less than it seems to.

Two live workers can also send the same key at the same moment. A provider has to handle that on its side. Stripe may answer with a `409`, and its guide says to wait and retry with the same key, not a new one.

## Sometimes the answer is to ask a person

For requests older than 24 hours, Stripe's advice is stricter than the last row of the table. It says to stop retrying, find out what happened, and contact support before repeating the operation. For a real payment that is the better default. The code can't tell "never happened" from "I can't find it", and what a mistake costs depends on the amount.

So `needs_review` should be a real state in the database, with a list that somebody looks at. Without it the code still makes that decision. It just doesn't tell anyone.

Many operations have neither a key nor a lookup, such as sending an email through a simple mail server. Then no design is safe. The choice is between maybe twice and maybe never, and it is better to make it on purpose.

## Questions for your own code

1. Is there a saved state between "new" and "paid", written before the request goes out?
2. Are the key and the time of the first attempt saved with it?
3. If the process dies on any line, what does the next worker see, and what will it do?
4. What happens to an order that is picked up after the key has expired?
5. Who sees the orders that can't be settled automatically?

## About the experiment

The provider is a fake, and a kind one. It always accepts the card, its lookup is always up to date, and nothing fails while the second worker is cleaning up. Real providers differ on all of these. A late request arrives after 90 seconds in the model.

The rules themselves are known. [Brandur Leach](https://brandur.org/idempotency-keys) covers the server side in detail, and Amazon has a [guide to idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs). What the experiment adds is a list of exactly which cases each design gets wrong. `python faults.py` prints it.
