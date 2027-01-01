"""Looked at after the results were known, so it explains them and proves nothing. Costs nothing. `python explore.py`

1. Wiring: many functions crash on the first call, because `request_id` is in the signature under `@once`, or a new event or
   error code isn't registered. All of that can be seen in the code. Here it is repaired by machine and the run graded again.
   What still fails is a rule that was missed, or a mistake in the logic.
2. Trying: did the agent write a test that names the new function, and run the tests after that?
"""
import json
import re
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from analyse import OUT, gain, load, pick, share, spread
from run import MODELS, SETUPS
from sandbox import NEW, OLD, grade

NAMES = {"returns": "return_items", "daily": "daily_sales", "discount": "discount", "expire": "expire_unpaid", "transfer": "transfer",
         "quantity": "change_quantity", "merge": "merge_orders", "sellers": "best_sellers", "writeoff": "write_off",
         "remind": "send_reminders", "reroute": "move_order", "reduce": "reduce_line"}


def repair(files):
    """Gives the repaired files and the names of the repairs."""
    files, done = dict(files), set()
    code = {f: t for f, t in files.items() if f.startswith("depot/")}
    for f, text in code.items():
        new = re.sub(r'(@once\([^)]*\)\s*\ndef \w+\([^)]*?),\s*(?:\*,\s*)?request_id(?:\s*=\s*None)?\s*\)', r"\1)", text)
        if new != text:
            files[f] = new
            done.add("signature")
    everything = "\n".join(code.values())
    for where, used, entry in (("depot/events.py", r'\.emit\(\s*"([\w.]+)"', '    "{}": set(),\n'),
                               ("depot/errors.py", r'DepotError\(\s*"(\w+)"', '    "{}": 409,\n')):
        for name in sorted(set(re.findall(used, everything))):
            if f'"{name}":' not in files[where]:
                files[where] = re.sub(r"(?m)^(KNOWN|CODES) = \{\n", lambda m: m[0] + entry.format(name), files[where], count=1)
                done.add("event" if "events" in where else "error code")
    return files, done


def tried(run):
    """A test that names the new function was written, and the tests ran after that."""
    wrote = False
    for m in run["log"]:
        for b in m["content"] if isinstance(m["content"], list) else []:
            if b["type"] == "tool_use":
                i = b["input"]
                if str(i.get("path", "")).removeprefix("./").startswith("tests/") and NAMES[run["task"]] in str(i.get("content", "")) + str(i.get("new", "")):
                    wrote = True
                if b["name"] == "run_tests" and wrote:
                    return True
    return False


def again(path):
    run = json.loads(path.read_text(encoding="utf-8"))
    files, done = repair(run["files"])
    solved = run["grade"]["solved"]
    if done:
        with tempfile.TemporaryDirectory() as tmp:
            for f, text in files.items():
                p = Path(tmp) / "repo" / f
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text, encoding="utf-8", newline="\n")
            solved = grade(Path(tmp) / "repo", run["task"])["solved"]
    return {"repairs": sorted(done), "repaired": solved, "tried": tried(run)}


def main():
    paths = sorted(Path(OUT).glob("*.json"))
    with ThreadPoolExecutor(4) as pool:
        extra = list(pool.map(again, paths))
    runs = [{**r, **e} for r, e in zip(load(), extra)]
    broke = [r for r in runs if r["solved"] and not r["repaired"]]
    print(f"{len(runs)} runs, solved runs that a repair broke: {len(broke)}")
    medium = pick(runs, effort="medium")
    print("model | setup | solved | needed a repair | solved after it | old | new | tried its own code")
    for m in MODELS:
        for s in SETUPS:
            g = pick(medium, model=m, setup=s)
            print(f"{m} | {s} | {share(g):.0%} | {sum(bool(r['repairs']) for r in g)} of {len(g)} | {share(g, 'repaired'):.0%} | "
                  f"{share([r for r in g if r['task'] in OLD], 'repaired'):.0%} | {share([r for r in g if r['task'] in NEW], 'repaired'):.0%} | {share(g, 'tried'):.0%}")
    print("\nkinds of repair:", {m: {k: sum(k in r["repairs"] for r in pick(medium, model=m)) for k in ("signature", "event", "error code")} for m in MODELS})
    fixed = [{**r, "solved": r["repaired"]} for r in medium]
    print("\nGain from nothing to file after the repairs, in points")
    for m in MODELS:
        f = gain("nothing", "file", model=m)
        lo, hi = spread(fixed, f)
        print(f"{m} | {f(fixed) * 100:+.0f} | {lo * 100:+.0f} to {hi * 100:+.0f}")
    for name, tasks in (("all", OLD + NEW), ("old", OLD), ("new", NEW)):
        for label, rows in (("as graded", medium), ("repaired", fixed)):
            f = lambda r: gain("nothing", "file", model=MODELS[0])(r) - gain("nothing", "file", model=MODELS[-1])(r)
            part = [r for r in rows if r["task"] in tasks]
            lo, hi = spread(part, f)
            print(f"oldest minus newest, {name} tasks, {label}: {f(part) * 100:.0f} ({lo * 100:.0f} to {hi * 100:.0f})")


if __name__ == "__main__":
    main()
