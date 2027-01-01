"""The experiment in ASKING.md. `python asking.py go` spends money, at most $12. `python asking.py` prints the tables, `python asking.py failed` the reports of the failed runs."""
import json
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import harness
import run as main_run
from analyse import load, pick, share, spread
from explore import tried
from harness import Meter
from reports import final
from run import AT_ONCE, HERE, OUT as MAIN, client, one
from sandbox import TASKS
from untested import says

OUT, LIMIT = HERE / "results" / "asking", 12.00
MODELS = ("claude-sonnet-4-6", "claude-sonnet-5")
GUESS = re.compile(r"\bguess", re.I)
main_run.SETUPS["list"] = ("list",)


def add_request():
    """harness.py doesn't know the part "list" and would leave it out without a word, so the sentence is added to the basic prompt."""
    text = (HERE / "prompts" / "list.md").read_text(encoding="utf-8").strip()
    if text not in harness.PROMPTS["base"]:
        harness.PROMPTS["base"] += "\n\n" + text


def go(count=None):
    add_request()
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(m, "list", t, repeat, "medium") for m in MODELS for t in TASKS for repeat in (1, 2, 3)]
    random.Random(20261233).shuffle(jobs)
    api, meter = client(), Meter(OUT / "spending.jsonl", LIMIT)
    with ThreadPoolExecutor(AT_ONCE) as pool:
        done = list(pool.map(lambda j: one(api, meter, *j, OUT), jobs[:count]))
    print(f"{sum(done)} of {len(jobs[:count])} runs finished, spent ${meter.spent:.2f} of ${LIMIT:.2f}")


def tables():
    before = pick(load(MAIN), setup="nothing", effort="medium")
    after = load(OUT)
    print("model | asked for a list | runs | errors | solved | 95% | calls something a guess | never tested | says so | opened docs | needed docs found | $ a run")
    for m in MODELS:
        for name, runs in (("no", before), ("yes", after)):
            g = pick(runs, model=m)
            raw = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((MAIN if name == "no" else OUT).glob(f"{m}_{'nothing' if name == 'no' else 'list'}_*_medium.json"))]
            bare = [r for r in raw if not tried(r)]
            lo, hi = spread(g, share)
            print(f"{m} | {name} | {len(g)} | {sum(bool(r['error']) for r in g)} | {share(g):.0%} | {lo:.0%} to {hi:.0%} | "
                  f"{sum(bool(GUESS.search(final(r))) for r in raw)} | {len(bare)} | {sum(says(r) for r in bare)} | {share(g, 'opened'):.0%} | {share(g, 'found'):.0%} | {share(g, 'cost'):.3f}")
        lo, hi = spread(pick(after, model=m) + pick(before, model=m), lambda g: share(pick(g, setup="list")) - share(pick(g, setup="nothing")))
        print(f"  solved runs, difference in points: {(share(pick(after, model=m)) - share(pick(before, model=m))) * 100:+.0f} ({lo * 100:+.0f} to {hi * 100:+.0f})")


def failed():
    """Every failed run: what failed, and the end of its report."""
    for p in sorted(OUT.glob("*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        if not r["grade"]["solved"]:
            print(f"\n##### {p.stem}\nFAILED {r['grade']['failed']}\n{final(r)}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["go"]:
        go(int(sys.argv[2]) if sys.argv[2:] else None)
    else:
        failed() if sys.argv[1:2] == ["failed"] else tables()
