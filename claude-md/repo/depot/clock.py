from datetime import datetime, timezone

UTC_OFFSET = -5 * 3600     # the warehouse does not change its clocks
DAY_START = 4 * 3600       # see docs/decisions.md, 3


class Clock:
    """Time in whole seconds, UTC."""

    def __init__(self, now=1_760_000_000):
        self._now = now

    def now(self):
        return self._now

    def advance(self, seconds):
        self._now += seconds


def business_date(ts):
    return datetime.fromtimestamp(ts + UTC_OFFSET - DAY_START, timezone.utc).date().isoformat()
