"""Are the hidden checks fair? The right answer must pass and every wrong one must fail."""
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from sandbox import TASKS, grade
import more
from solutions import SOLUTIONS, WRONG, apply

SOLUTIONS, WRONG = {**SOLUTIONS, **more.SOLUTIONS}, {**WRONG, **more.WRONG}


def attempt(task, name, edits):
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        shutil.copytree(HERE.parent / "repo", repo, ignore=shutil.ignore_patterns("__pycache__"))
        apply(repo, edits)
        return task, name, grade(repo, task)


only = sys.argv[1:] or TASKS
jobs = [(t, "nothing done", []) for t in only] + [(t, "right", SOLUTIONS[t]) for t in only]
jobs += [("returns", "right, total goes down", SOLUTIONS["returns"] + [("depot/orders.py", '    order["lines"] += new\n', '    order["lines"] += new\n    order["total"] -= refund\n')]) for t in only if t == "returns"]
jobs += [(t, name, SOLUTIONS[t] + [edit]) for t in only for name, *edit in WRONG[t]]
with ThreadPoolExecutor(4) as pool:
    done = list(pool.map(lambda j: attempt(*j), jobs))
bad = 0
for task, name, g in done:
    ok = g["solved"] == name.startswith("right")
    bad += not ok
    print("ok " if ok else "BAD", task, "|", name, "|", g["passed"], "passed, failed:", ", ".join(g["failed"]) or "-")
    if not ok:
        print(g["text"][-1500:])
print(f"{len(done)} answers, {bad} graded wrongly")
sys.exit(bool(bad))
