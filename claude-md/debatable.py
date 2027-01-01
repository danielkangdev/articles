"""One check is open to debate, so the results are shown with and without it. Costs nothing. `python debatable.py`

In `expire`, an unpaid order from the old system has to be voided too. The documents say that its stock must be left alone. They don't say
whether it may be voided. Some answers skip these orders and say so, and that is a reasonable choice. Below, a run that failed
for this reason only counts as solved.
"""
import json
from pathlib import Path

from analyse import OUT as MAIN, gain, load, pick, share, spread
from followup import OUT as FOLLOWUP
from run import MODELS, SETUPS


def both(folder):
    runs = load(folder)
    for r, p in zip(runs, sorted(Path(folder).glob("*.json"))):
        grade = json.loads(p.read_text(encoding="utf-8"))["grade"]
        skipped = r["task"] == "expire" and grade["failed"] == ["test_imported_leaves_stock_alone"] and "not found in" in grade["text"]
        r["strict"], r["solved"] = r["solved"], r["solved"] or (skipped and grade["kept_old_tests"])
    return runs


def main():
    runs = both(MAIN) + both(FOLLOWUP)
    print("model | setup | effort | as graded | with the debatable runs | 95%")
    for m in MODELS:
        for s in SETUPS:
            for e in ("low", "medium", "high"):
                g = pick(runs, model=m, setup=s, effort=e)
                if g:
                    lo, hi = spread(g, share)
                    print(f"{m} | {s} | {e} | {sum(r['strict'] for r in g)} of {len(g)}, {share(g, 'strict'):.0%} | {sum(r['solved'] for r in g)}, {share(g):.0%} | {lo:.0%} to {hi:.0%}")
    medium = pick(runs, effort="medium")
    for m in MODELS:
        f = gain("nothing", "file", model=m)
        lo, hi = spread(medium, f)
        print(f"{m} nothing to file {f(medium) * 100:+.0f} ({lo * 100:.0f} to {hi * 100:.0f})")
    f = lambda r: gain("nothing", "file", model=MODELS[0])(r) - gain("nothing", "file", model=MODELS[-1])(r)
    lo, hi = spread(medium, f)
    print(f"oldest minus newest {f(medium) * 100:.0f} ({lo * 100:.0f} to {hi * 100:.0f})")
    print(f"4.6, line to file {gain('line', 'file', model=MODELS[0])(medium) * 100:+.0f}")


if __name__ == "__main__":
    main()
