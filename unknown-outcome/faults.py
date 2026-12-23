"""Charge a customer once, whatever the network and the client process do.

Standard library only. `python faults.py` runs every case for every design.

Every design saves the order as "sending" before it calls the provider, so they
differ only in what they do when the outcome is unknown. State lives in SQLite,
so a crash loses whatever was only in memory. The payment provider is a small
fake with idempotency keys that expire. Time is a counter, in seconds.
"""
import sqlite3
from collections import Counter

TIMEOUT = 10
KEY_LIFETIME = 24 * 3600
LATE_BY = 90            # a "late" request reaches the provider this long after sending
MINUTE, TWO_DAYS = 60, 2 * 24 * 3600

# (what the network does to the first request, what happens to the worker,
#  how long until another worker picks the order up, how long until a stalled worker wakes)
# Situations in which the same things happen are listed once. For example, a worker
# that dies before sending looks just like one whose request was lost, and one that
# stalls for a minute looks just like one whose request was late.
CASES = (
    [(net, "keeps running", None, None) for net in ("ok", "request lost", "reply lost", "request late")]
    + [(None, "dies before sending", TWO_DAYS, None)]
    + [("ok", "dies after sending", MINUTE, None), ("ok", "dies after sending", TWO_DAYS, None),
       ("request late", "dies after sending", MINUTE, None)]
    + [(net, "dies after its retry, before saving", d, None)
       for net in ("request lost", "reply lost", "request late") for d in (MINUTE, TWO_DAYS)]
    + [("ok", "stalls before sending", MINUTE, TWO_DAYS)]
)

DESIGNS = {
    # name: (what to do when unknown, kind of key)
    "mark it failed": ("give up", None),
    "retry, no key": ("retry", None),
    "retry, key only in memory": ("retry", "memory"),
    "look up, then retry, no key": ("look up", None),
    "retry, saved key": ("retry", "saved"),
    "look up, then retry, saved key": ("look up", "saved"),
}


class Provider:
    def __init__(self):
        self.now, self.charges, self.keys, self.pending = 0, 0, {}, []

    def advance(self, seconds):
        end = self.now + seconds
        for item in sorted(self.pending, key=lambda i: i[0]):
            if item[0] <= end:
                self.pending.remove(item)
                self.now = item[0]
                self.receive(item[1])
        self.now = end

    def receive(self, key):
        if key is not None:
            seen = self.keys.get(key)
            if seen is not None and self.now - seen < KEY_LIFETIME:
                return
            self.keys[key] = self.now
        self.charges += 1

    def charge(self, key, net="ok"):
        """True if the client gets an answer, False if it hears nothing."""
        if net == "request late":
            self.pending.append((self.now + LATE_BY, key))
        elif net != "request lost":
            self.receive(key)
        if net != "ok":
            self.advance(TIMEOUT)
        return net == "ok"


class Worker:
    """One process working on the one order in the database."""

    count = 0

    def __init__(self, design, provider, db):
        self.action, self.key_kind = DESIGNS[design]
        self.provider, self.db = provider, db
        Worker.count += 1
        self.memory_key = f"key-{Worker.count}"

    def save(self, state, key=None):
        # Paid and failed are final. A worker that wakes up late must not overwrite them.
        self.db.execute("update orders set state = ?, key = coalesce(key, ?) where state in ('new', 'sending')",
                        (state, key))
        self.db.commit()

    def key(self):
        if self.key_kind == "saved":
            return self.db.execute("select key from orders").fetchone()[0]
        return self.memory_key if self.key_kind == "memory" else None

    def prepare(self):
        self.save("sending", self.memory_key if self.key_kind == "saved" else None)

    def send(self, net):
        return self.provider.charge(self.key(), net)

    def settle(self):
        """The outcome is unknown. Return the state to record."""
        if self.action == "give up":
            return "failed"
        if self.action == "look up" and self.provider.charges:
            return "paid"
        self.provider.charge(self.key())
        return "paid"


def simulate(design, net, worker, delay, wake):
    """Return (number of charges, recorded state)."""
    provider = Provider()
    db = sqlite3.connect(":memory:")
    db.execute("create table orders (state text, key text)")
    db.execute("insert into orders values ('new', null)")
    first = Worker(design, provider, db)
    first.prepare()

    if worker == "keeps running":
        first.save("paid" if first.send(net) else first.settle())
    elif worker == "dies after sending":
        first.send(net)
    elif worker == "dies after its retry, before saving":
        first.send(net)
        first.settle()

    if delay:
        provider.advance(delay)
        second = Worker(design, provider, db)
        second.save(second.settle())
        if wake:
            provider.advance(wake)
            first.send(net)
            first.save("paid")
    provider.advance(10 * LATE_BY)      # let anything still on its way arrive
    state = db.execute("select state from orders").fetchone()[0]
    db.close()
    return provider.charges, state


def outcome(design, case):
    charges, state = simulate(design, *case)
    if charges > 1:
        return "charged twice"
    if (charges == 1) != (state == "paid"):
        return "wrong record"
    return "charged once" if charges else "not charged"


KINDS = ("charged once", "not charged", "wrong record", "charged twice")

if __name__ == "__main__":
    print(f"{len(CASES)} cases per design\n")
    print(f"{'design':32}" + "".join(f"{k:>15}" for k in KINDS))
    for design in DESIGNS:
        c = Counter(outcome(design, case) for case in CASES)
        print(f"{design:32}" + "".join(f"{c[k]:15}" for k in KINDS))
    for design in DESIGNS:
        print(f"\n{design}: cases other than 'charged once'")
        for case in CASES:
            o = outcome(design, case)
            if o != "charged once":
                net, worker, delay, wake = case
                span = {MINUTE: "1 minute", TWO_DAYS: "2 days"}
                when = f"; next worker after {span[delay]}" if delay else ""
                when += f"; wakes {span[wake]} later" if wake else ""
                print(f"  {o:14} network: {net or 'not used'}; worker {worker}{when}")
