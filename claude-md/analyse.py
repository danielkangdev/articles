"""Tables from the saved runs. Costs nothing. `python analyse.py [folder]`"""
import json
import random
import sys
from pathlib import Path

from run import MODELS, OUT, SETUPS
from sandbox import NEW, OLD, TASKS

# The documents that hold the rules a task's checks look at, beyond docs/decisions.md. Written before the main runs.
NEEDED = {
    "returns": ("notes/2025-06-inspection", "sales/loyalty", "operations/stocktaking", "finance/gift-cards", "operations/old-system"),
    "daily": ("finance/gift-cards", "sales/samples", "sales/test-orders", "operations/night-shift", "operations/old-system"),
    "discount": ("finance/gift-cards", "notes/2025-03-lawyer"),
    "expire": ("finance/wholesale", "operations/complaints", "operations/picking", "operations/old-system"),
    "transfer": ("operations/stocktaking", "operations/cold-store", "integrations/shelf-labels"),
    "quantity": ("sales/campaigns", "operations/picking", "operations/old-system"),
    "merge": ("sales/campaigns", "operations/picking"),
    "sellers": ("finance/gift-cards", "sales/samples", "sales/test-orders", "operations/night-shift", "operations/old-system"),
    "writeoff": ("operations/stocktaking", "integrations/shelf-labels"),
    "remind": ("finance/wholesale", "operations/complaints"),
    "reroute": ("operations/picking", "operations/old-system"),
    "reduce": ("finance/gift-cards", "notes/2025-03-lawyer", "sales/loyalty"),
}


def load(folder=OUT):
    runs = []
    for p in sorted(Path(folder).glob("*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        opened, shown = set(), ""
        for m in r["log"]:
            for b in m["content"] if isinstance(m["content"], list) else []:
                if b["type"] == "tool_use" and b["name"] == "read_file":
                    opened.add(str(b["input"].get("path", "")).removeprefix("./"))
                if b["type"] == "tool_result":
                    shown += b["content"] + "\n"
        need = [f"docs/{d}.md" for d in NEEDED[r["task"]]]
        runs.append({"model": r["model"], "setup": r["setup"], "task": r["task"], "repeat": r["repeat"], "effort": r["effort"],
                     "solved": r["grade"]["solved"], "failed": r["grade"]["failed"], "error": r["error"],
                     "cost": sum(c["cost"] for c in r["calls"]), "calls": len(r["calls"]),
                     "output": sum(c["output"] for c in r["calls"]), "seconds": sum(c["seconds"] for c in r["calls"]),
                     "opened": any(f.startswith("docs/") for f in opened), "docs": sum(f.startswith("docs/") for f in opened),
                     "found": sum(d in opened or f"{d}:" in shown for d in need) / len(need)})
    return runs


def share(runs, field="solved"):
    return sum(r[field] for r in runs) / len(runs) if runs else float("nan")


def pick(runs, **want):
    return [r for r in runs if all(r[k] == v for k, v in want.items())]


def spread(runs, measure, times=4000):
    """95% interval from drawing whole tasks again, because runs of one task are alike."""
    rng, by = random.Random(1), {t: [r for r in runs if r["task"] == t] for t in TASKS}
    names = [t for t in TASKS if by[t]]
    values = sorted(measure([r for t in rng.choices(names, k=len(names)) for r in by[t]]) for _ in range(times))
    return values[int(times * .025)], values[int(times * .975) - 1]


def gain(a, b, **where):
    """How much more setup b solves than setup a."""
    return lambda runs: share(pick(runs, setup=b, **where)) - share(pick(runs, setup=a, **where))


def main(folder):
    every = load(folder)
    runs = pick(every, effort="medium")
    print(f"{len(every)} runs, {sum(bool(r['error']) for r in every)} with an error, ${sum(r['cost'] for r in every):.2f}\n")
    print("model | setup | runs | solved | 95% | old tasks | new tasks | opened docs | needed docs found | $ a run | $ a solved run | calls")
    for m in MODELS:
        for s in SETUPS:
            g = pick(runs, model=m, setup=s)
            if g:
                lo, hi = spread(g, share)
                solved = sum(r["solved"] for r in g)
                print(f"{m} | {s} | {len(g)} | {share(g):.0%} | {lo:.0%} to {hi:.0%} | {share([r for r in g if r['task'] in OLD]):.0%} | "
                      f"{share([r for r in g if r['task'] in NEW]):.0%} | {share(g, 'opened'):.0%} | {share(g, 'found'):.0%} | {share(g, 'cost'):.3f} | "
                      f"{sum(r['cost'] for r in g) / solved if solved else float('nan'):.3f} | {share(g, 'calls'):.1f}")
    print("\nGain in solved runs, in points")
    for m in MODELS:
        for a, b in (("nothing", "file"), ("nothing", "line"), ("line", "file")):
            f = gain(a, b, model=m)
            lo, hi = spread(runs, f)
            print(f"{m} | {a} to {b} | {f(runs) * 100:+.0f} | {lo * 100:+.0f} to {hi * 100:+.0f}")
    f = lambda r: gain("nothing", "file", model=MODELS[0])(r) - gain("nothing", "file", model=MODELS[-1])(r)
    lo, hi = spread(runs, f)
    print(f"\nThe file's gain is {f(runs) * 100:.0f} points larger on the oldest than on the newest model ({lo * 100:.0f} to {hi * 100:.0f})")
    print("Leaving out one task at a time:", ", ".join(f"{t} {f([r for r in runs if r['task'] != t]) * 100:.0f}" for t in TASKS))
    print("\nEffort, with nothing given")
    for m in (MODELS[0], MODELS[-1]):
        for e in ("low", "medium", "high"):
            g = pick(every, model=m, setup="nothing", effort=e)
            if g:
                print(f"{m} | {e} | {len(g)} | solved {share(g):.0%} | opened docs {share(g, 'opened'):.0%} | ${share(g, 'cost'):.3f}")
    print("\nSolved runs by task (nothing / line / file)")
    for t in TASKS:
        print(t, "|", " | ".join("/".join(str(sum(r["solved"] for r in pick(runs, model=m, setup=s, task=t))) for s in SETUPS) for m in MODELS))


if __name__ == "__main__":
    main(sys.argv[1] if sys.argv[1:] else OUT)
