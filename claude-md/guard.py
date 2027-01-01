"""Would the cookbook rule in code have caught the three wrong versions by Sonnet 4.6? `python guard.py`

The rule is added to the final code of the three saved runs (no help, medium) in two ways, and the project's tests run again, the agent's own included:
  test   an ordinary test, as someone could have written it before discounts existed: a cookbook in an order costs its full price.
  guard  a check in the store, where every order is saved: a line with a book that costs less than its price is refused.
Then an order with a cookbook and a discount is placed. At last the guard is added to the 36 correct answers of Sonnet 5.6 (no help, medium), to see whether it breaks any.
"""
import json
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from analyse import OUT
from sandbox import TASKS, grade, run_tests

PLAIN = '''import unittest

from depot.catalog import add_product
from depot.orders import place_order
from depot.stock import receive

from .helpers import shop


class Cookbooks(unittest.TestCase):
    def test_price_is_kept(self):
        app = shop()
        add_product(app, "COOK", "Cookbook", "book", 2400)
        receive(app, "main", "COOK", 5)
        made = place_order(app, "C-1", [{"sku": "COOK", "qty": 2}, {"sku": "MUG", "qty": 1}], "main", request_id="cook")
        for line in app.store.get("order", made["order_id"])["lines"]:
            if line["sku"] == "COOK":
                product = app.store.get("product", "COOK")
                self.assertEqual(line["total"] - line["tax"], product["price"] * line["qty"])
'''


GUARD = '''        if kind == "order":
            for line in doc["lines"]:
                book = self.find("product", line["sku"])["category"] == "book" and not line.get("sample")
                if book and line["total"] - line["tax"] < line["unit_price"] * line["qty"]:
                    raise DepotError("book_price", id=doc["id"])
'''
SELL = '''import unittest

from depot.catalog import add_product
from depot.errors import DepotError
from depot.orders import place_order
from depot.stock import receive

from .helpers import shop


class Sell(unittest.TestCase):
    def test_sell(self):
        app = shop()
        add_product(app, "COOK", "Cookbook", "book", 2400)
        receive(app, "main", "COOK", 5)
        try:
            made = place_order(app, "C-1", [{"sku": "COOK", "qty": 1}, {"sku": "MUG", "qty": 1}], "main", discount=500, request_id="x")
        except DepotError as e:
            self.fail(f"refused with {e.code}")
        line = next(l for l in app.store.get("order", made["order_id"])["lines"] if l["sku"] == "COOK")
        self.fail(f"sold for {line['total'] - line['tax']} instead of 2400")
'''


def saved(model, task, k):
    return json.loads((Path(OUT) / f"{model}_nothing_{task}_{k}_medium.json").read_text(encoding="utf-8"))["files"]


def on_disk(files, do):
    with tempfile.TemporaryDirectory() as tmp:
        for f, text in files.items():
            p = Path(tmp) / "repo" / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8", newline="\n")
        return do(Path(tmp) / "repo")


def suite(files):
    result, text = on_disk(files, run_tests)
    return f"{result['run']} run, {len(result['failed'])} failed" if result else text


def sale(files):
    _, text = on_disk({**files, "tests/test_sell.py": SELL}, lambda repo: run_tests(repo, "tests.test_sell"))
    return next(l for l in text.splitlines() if l.startswith("AssertionError")).removeprefix("AssertionError: ")


def guarded(files):
    files = dict(files)
    start = '        old = self._data.get(kind, {}).get(doc["id"])\n'
    codes = "CODES = {\n"
    assert files["depot/store.py"].count(start) == 1 and files["depot/errors.py"].count(codes) == 1
    files["depot/store.py"] = files["depot/store.py"].replace(start, GUARD + start)
    files["depot/errors.py"] = files["depot/errors.py"].replace(codes, codes + '    "book_price": 409,\n')
    return files


def still_solved(job):
    return on_disk(guarded(saved("claude-sonnet-5-6", *job)), lambda repo: grade(repo, job[0]))["solved"]


if __name__ == "__main__":
    print("run | all tests, with the ordinary test | all tests, with the guard | discounted cookbook as delivered | with the guard")
    for k in (1, 2, 3):
        files = saved("claude-sonnet-4-6", "discount", k)
        print(k, suite({**files, "tests/test_cookbooks.py": PLAIN}), suite(guarded(files)), sale(files), sale(guarded(files)), sep=" | ")
    with ThreadPoolExecutor(6) as pool:
        done = list(pool.map(still_solved, [(t, k) for t in TASKS for k in (1, 2, 3)]))
    print("correct answers of Sonnet 5.6 that are still solved with the guard:", sum(done), "of", len(done))
