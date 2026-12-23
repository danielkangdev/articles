"""Checks the numbers in the article: python -m unittest"""
import unittest
from collections import Counter

import faults


def trace(design, case):
    """What the provider received, to the nearest hour, and how it ended."""
    log, receive = [], faults.Provider.receive

    def spy(self, key):
        log.append((round(self.now / 3600), key and key.split("-")[0]))
        receive(self, key)

    faults.Provider.receive = spy
    try:
        return faults.simulate(design, *case), tuple(log)
    finally:
        faults.Provider.receive = receive


def twice(design):
    return [c for c in faults.CASES if faults.outcome(design, c) == "charged twice"]


class FaultsTest(unittest.TestCase):
    def test_table(self):
        want = {"mark it failed": (1, 4, 10, 0), "retry, no key": (3, 0, 0, 12),
                "retry, key only in memory": (5, 0, 0, 10), "look up, then retry, no key": (10, 0, 0, 5),
                "retry, saved key": (10, 0, 0, 5), "look up, then retry, saved key": (14, 0, 0, 1)}
        self.assertEqual(set(want), set(faults.DESIGNS))
        for design, row in want.items():
            c = Counter(faults.outcome(design, case) for case in faults.CASES)
            self.assertEqual(tuple(c[k] for k in faults.KINDS), row, design)

    def test_no_two_cases_do_the_same_thing(self):
        seen = {tuple(trace(d, c) for d in faults.DESIGNS) for c in faults.CASES}
        self.assertEqual((len(seen), len(faults.CASES)), (15, 15))

    def test_which_cases_charge_twice(self):
        self.assertTrue(all(faults.TWO_DAYS in c for c in twice("retry, saved key")))
        self.assertEqual(Counter(c[0] for c in twice("look up, then retry, no key")), {"request late": 4, "ok": 1})
        self.assertEqual(twice("look up, then retry, saved key"),
                         [("ok", "stalls before sending", faults.MINUTE, faults.TWO_DAYS)])

    def test_final_state_is_not_overwritten(self):
        case = ("ok", "stalls before sending", faults.MINUTE, faults.TWO_DAYS)
        self.assertEqual(faults.simulate("mark it failed", *case), (1, "failed"))


if __name__ == "__main__":
    unittest.main()
