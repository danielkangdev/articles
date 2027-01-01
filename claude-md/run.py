"""The main experiment. `python run.py go` spends money. analyse.py reads the results."""
import json
import os
import random
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import anthropic

from harness import Meter, work
from sandbox import TASKS, grade

HERE = Path(__file__).resolve().parent
LIMIT = 83.00                     # dollars. With the $6.30 of the pilots this stays under $90.
ROOM = 0.60                       # don't start a run with less than this left
AT_ONCE = 6
MODELS = ("claude-sonnet-4-6", "claude-sonnet-5", "claude-sonnet-5-5", "claude-sonnet-5-6")
SETUPS = {"nothing": (), "line": ("line",), "file": ("facts",)}
OUT = HERE / "results" / "main"


def jobs():
    """Whole rounds, each in its own random order, so that time of day falls on every setup alike.

    The effort runs come last. If the money ends early, whole rounds are still complete.
    """
    rng, out = random.Random(20261231), []
    for repeat in (1, 2, 3):
        block = [(m, s, t, repeat, "medium") for m in MODELS for s in SETUPS for t in TASKS]
        rng.shuffle(block)
        out += block
    extra = [(m, "nothing", t, repeat, effort) for m, effort in ((MODELS[0], "high"), (MODELS[-1], "low"))
             for t in TASKS for repeat in (1, 2)]
    rng.shuffle(extra)
    return out + extra


def client():
    """Reads the key from the variable ANTHROPIC_API_KEY."""
    return anthropic.Anthropic(max_retries=0, timeout=300)


def one(api, meter, model, setup, task, repeat, effort, out):
    """One run, saved whatever happens. Gives False when the money is gone."""
    id = f"{model}_{setup}_{task}_{repeat}_{effort}"
    if (out / f"{id}.json").exists():
        return True
    if meter.limit - meter.spent < ROOM:
        return False
    with tempfile.TemporaryDirectory() as tmp:
        run = work(api, meter, model, SETUPS[setup], task, Path(tmp) / "repo", id, effort)
        run.update(setup=setup, repeat=repeat, grade=grade(Path(tmp) / "repo", task))
    cut = (run["error"] or "").startswith("OverBudget")
    part = out / f"{id}.part"
    part.write_text(json.dumps(run, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(part, out / (f"{id}.cut" if cut else f"{id}.json"))      # a run cut short is kept but not counted
    print(id, "CUT" if cut else "solved" if run["grade"]["solved"] else "FAILED " + ",".join(run["grade"]["failed"]),
          f"${sum(c['cost'] for c in run['calls']):.3f}", run["error"] or "", flush=True)
    return not cut


def go(count=None):
    OUT.mkdir(parents=True, exist_ok=True)
    api, meter = client(), Meter(OUT / "spending.jsonl", LIMIT)
    todo = [j for j in jobs() if not (OUT / f"{'_'.join(map(str, j))}.json").exists()][:count]
    with ThreadPoolExecutor(AT_ONCE) as pool:
        done = list(pool.map(lambda j: one(api, meter, *j, OUT), todo))
    print(f"{sum(done)} of {len(todo)} runs finished, spent ${meter.spent:.2f} of ${LIMIT:.2f}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["go"]:
        go(int(sys.argv[2]) if sys.argv[2:] else None)
    else:
        sys.exit(__doc__)
