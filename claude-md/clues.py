"""The four counts in IDEA.md. Costs nothing. `python clues.py`"""
import collections
import json
import math
import re
from pathlib import Path

from analyse import NEEDED, OUT as MAIN
from explore import repair, tried
from followup import OUT as FOLLOWUP
from run import HERE, MODELS
from sandbox import TASKS

COMMON = set("""a about above after all also an and any are as at be because been before being below but by can can't could did do does doesn't don't
each else every few for from get gets give gives go goes had has have he her here his how i if in into is isn't it its just like make makes more most much
must my no nobody not now of on one only or other our out over people same she should so some something somebody such than that the their them then there these
they things this those to too under until up us use very want wants was we were what when where which while who why will with without would you your""".split())
DOCS = {str(p.relative_to(HERE / "repo" / "docs"))[:-3].replace("\\", "/"): p.read_text(encoding="utf-8") for p in sorted((HERE / "repo" / "docs").rglob("*.md"))}


def words(text):
    return [w[:5] for w in re.findall(r"[a-z]+(?:'t)?", text.lower()) if len(w) > 2 and w not in COMMON]


def ranks(task):
    """The documents in the order in which a plain search for the words of the task would give them."""
    bags = {d: collections.Counter(words(d + " " + t)) for d, t in DOCS.items()}
    mean = sum(sum(b.values()) for b in bags.values()) / len(bags)
    score = collections.Counter()
    for w in set(words(task)):
        n = sum(w in b for b in bags.values())
        for d, b in bags.items():
            score[d] += math.log(1 + (len(bags) - n + .5) / (n + .5)) * b[w] * 2.5 / (b[w] + 1.5 * (.25 + .75 * sum(b.values()) / mean))
    return sorted(DOCS, key=lambda d: (-score[d], d))


def blocks(run):
    return [b for m in run["log"] if isinstance(m["content"], list) for b in m["content"]]


def asked(run, task):
    """Number of searches, and the words in them that were neither in the task nor in anything read before."""
    searches, seen, new = 0, set(words(task)), []
    for b in blocks(run):
        if b["type"] == "tool_use" and b["name"] == "search":
            searches += 1
            fresh = set(words(re.sub(r"\\[a-zA-Z]|\(\?[a-z]+\)", " ", str(b["input"].get("pattern", ""))))) - seen
            new += sorted(fresh)
            seen |= fresh
        if b["type"] == "tool_result":
            seen |= set(words(b["content"]))
    return searches, new


def main():
    tasks = {t: (HERE / "tasks" / f"{t}.md").read_text(encoding="utf-8") for t in TASKS}
    place = {(t, d): ranks(tasks[t]).index(d) + 1 for t in TASKS for d in NEEDED[t]}
    print("needed documents:", len(place), "| with a clue:", sum(r <= 5 for r in place.values()))
    for t in TASKS:
        print(" ", t, {d: place[t, d] for d in NEEDED[t]})
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(MAIN).glob("*_medium.json"))]
    print("\nmodel | setup | found with a clue | found without | difference in points")
    for m in MODELS:
        for s in ("nothing", "line"):
            hit = {True: [], False: []}
            for r in runs:
                if (r["model"], r["setup"]) == (m, s):
                    opened = {str(b["input"].get("path", "")).removeprefix("./") for b in blocks(r) if b["type"] == "tool_use" and b["name"] == "read_file"}
                    shown = "\n".join(b["content"] for b in blocks(r) if b["type"] == "tool_result")
                    for d in NEEDED[r["task"]]:
                        hit[place[r["task"], d] <= 5].append(f"docs/{d}.md" in opened or f"docs/{d}.md:" in shown)
            a, b = (sum(hit[k]) / len(hit[k]) for k in (True, False))
            print(f"{m} | {s} | {a:.0%} of {len(hit[True])} | {b:.0%} of {len(hit[False])} | {(a - b) * 100:+.0f}")
    print("\nmodel | effort | searches in a run without help | new words in a run | the most common ones")
    bare = [r for r in (json.loads(p.read_text(encoding="utf-8")) for f in (MAIN, FOLLOWUP) for p in sorted(Path(f).glob("*_nothing_*.json")))]
    for m in MODELS:
        for e in ("low", "medium", "high"):
            g = [r for r in bare if (r["model"], r["effort"]) == (m, e)]
            if g:
                searches, new, which = 0, 0, collections.Counter()
                for r in g:
                    n, fresh = asked(r, tasks[r["task"]])
                    searches, new = searches + n, new + len(fresh)
                    which.update(fresh)
                print(f"{m} | {e} | {searches / len(g):.1f} | {new / len(g):.1f} | {', '.join(w for w, _ in sorted(which.items(), key=lambda x: (-x[1], x[0]))[:12])}")
    print("\nruns without help | tested its new function | runs | with a loud mistake | solved")
    for name, g in [("all", bare)] + [(m, [r for r in bare if r["model"] == m]) for m in MODELS]:
        for yes in (True, False):
            part = [r for r in g if tried(r) == yes]
            if part:
                loud = sum(bool(repair(r["files"])[1]) for r in part)
                print(f"{name} | {'yes' if yes else 'no'} | {len(part)} | {loud}, {loud / len(part):.0%} | {sum(r['grade']['solved'] for r in part)}, {sum(r['grade']['solved'] for r in part) / len(part):.0%}")

    print("\nfailed runs without help that tested the new function | their last test run passed")
    for m in MODELS:
        g = [r for r in bare if r["model"] == m and tried(r) and not r["grade"]["solved"]]
        last = []
        for r in g:
            ids = {b["id"] for b in blocks(r) if b["type"] == "tool_use" and b["name"] == "run_tests"}
            last.append([b["content"] for b in blocks(r) if b["type"] == "tool_result" and b["tool_use_id"] in ids][-1].rstrip())
        print(f"{m} | {len(g)} | {sum(x.splitlines()[-1].startswith('OK') for x in last)}")
    print("\nmodel | effort | documents opened in a run without help")
    for m in MODELS:
        for e in ("low", "medium", "high"):
            g = [{str(b["input"].get("path", "")).removeprefix("./") for b in blocks(r) if b["type"] == "tool_use" and b["name"] == "read_file"}
                 for r in bare if (r["model"], r["effort"]) == (m, e)]
            if g:
                print(f"{m} | {e} | {sum(sum(d.startswith('docs/') for d in x) for x in g) / len(g):.1f}")
    print("\nSonnet 4.6, discount, no help, medium | tests it wrote | failed checks")
    for r in bare:
        if (r["model"], r["task"], r["effort"]) == (MODELS[0], "discount", "medium"):
            text = "\n".join(str(b["input"].get("content", "")) + str(b["input"].get("new", "")) for b in blocks(r) if b["type"] == "tool_use" and "tests/" in str(b["input"].get("path", "")))
            print(len(set(re.findall(r"def (test_\w+)", text))), r["grade"]["failed"])


if __name__ == "__main__":
    main()
