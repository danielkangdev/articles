"""The follow-up in FOLLOWUP.md. `python followup.py go` spends money, at most $12."""
import random
import sys
from concurrent.futures import ThreadPoolExecutor

from analyse import load, pick, share, spread
from harness import Meter
from run import AT_ONCE, HERE, OUT as MAIN, client, one
from sandbox import NEW, OLD, TASKS

OUT, LIMIT = HERE / "results" / "followup", 12.00
MODELS = ("claude-sonnet-5", "claude-sonnet-5-5")


def go():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(m, "nothing", t, repeat, "high") for m in MODELS for t in TASKS for repeat in (1, 2, 3)]
    random.Random(20261232).shuffle(jobs)
    api, meter = client(), Meter(OUT / "spending.jsonl", LIMIT)
    with ThreadPoolExecutor(AT_ONCE) as pool:
        done = list(pool.map(lambda j: one(api, meter, *j, OUT), jobs))
    print(f"{sum(done)} of {len(jobs)} runs finished, spent ${meter.spent:.2f} of ${LIMIT:.2f}")


def tables():
    runs = load(OUT) + [r for r in load(MAIN) if r["setup"] == "nothing"]
    print("model | effort | runs | errors | solved | 95% | old | new | opened docs | needed docs found | $ a run")
    for m in MODELS + ("claude-sonnet-5-6",):
        for e in ("low", "medium", "high"):
            g = pick(runs, model=m, effort=e)
            if g:
                lo, hi = spread(g, share)
                print(f"{m} | {e} | {len(g)} | {sum(bool(r['error']) for r in g)} | {share(g):.0%} | {lo:.0%} to {hi:.0%} | "
                      f"{share([r for r in g if r['task'] in OLD]):.0%} | {share([r for r in g if r['task'] in NEW]):.0%} | "
                      f"{share(g, 'opened'):.0%} | {share(g, 'found'):.0%} | {share(g, 'cost'):.3f}")


if __name__ == "__main__":
    go() if sys.argv[1:] == ["go"] else tables()
