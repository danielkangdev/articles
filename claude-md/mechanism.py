"""Looked at after the results were known. Which documents were opened, how the agents searched, and did finding them help? `python mechanism.py`"""
import collections
import json
from pathlib import Path

from analyse import NEEDED, OUT, load, pick, share
from explore import tried
from run import MODELS, SETUPS

runs = load()
for r, p in zip(runs, sorted(Path(OUT).glob("*.json"))):
    log = json.loads(p.read_text(encoding="utf-8"))["log"]
    uses = [b for m in log if isinstance(m["content"], list) for b in m["content"] if b["type"] == "tool_use"]
    r["searches"] = sum(b["name"] == "search" for b in uses)
    r["read"] = {str(b["input"].get("path", "")).removeprefix("./")[5:-3] for b in uses
                 if b["name"] == "read_file" and "docs/" in str(b["input"].get("path", ""))}
print("model | setup | docs opened | searches | opened decisions.md | all needed docs found: runs, solved | not all found: runs, solved")
for m in MODELS:
    for s in SETUPS:
        g = pick(runs, model=m, setup=s, effort="medium")
        a, b = [r for r in g if r["found"] == 1], [r for r in g if r["found"] < 1]
        print(f"{m} | {s} | {share(g, 'docs'):.1f} | {share(g, 'searches'):.1f} | {sum('decisions' in r['read'] for r in g)} | "
              f"{len(a)}, {sum(r['solved'] for r in a)} | {len(b)}, {sum(r['solved'] for r in b)}")
for m in MODELS:
    g = pick(runs, model=m, setup="line", effort="medium")
    print(m, "line, most read:", sorted(collections.Counter(d for r in g for d in r["read"]).items(), key=lambda x: (-x[1], x[0]))[:7])

print("\nSonnet 4.6 after the sentence")
g = pick(runs, model=MODELS[0], setup="line", effort="medium")
basics = {"glossary", "decisions", "onboarding"}
print("opened the glossary or decisions.md:", sum(bool(r["read"] & {"glossary", "decisions"}) for r in g), "of", len(g))
print("other documents opened, number of runs:", dict(sorted(collections.Counter(len({d for d in r["read"] if d} - basics) for r in g).items())))

print("\nRuns with the file that failed only on old orders with a return, or only on the day with nothing but gift cards")
for m in MODELS:
    bad = [r for r in pick(runs, model=m, setup="file", effort="medium") if not r["solved"]]
    print(m, "failed", len(bad), "| old orders with a return:", sum(set(r["failed"]) <= {"test_imported_return_line_counts_against", "test_imported_with_return"} for r in bad),
          "| gift cards in daily:", sum(r["task"] == "daily" and r["failed"] == ["test_gift_cards_are_not_sales"] for r in bad))

print("\nHow Sonnet 5.6 came across the lawyer's rule without help: the call whose answer first showed it")
for p in sorted(Path(OUT).glob("claude-sonnet-5-6_nothing_discount_*.json")):
    uses = {}
    for m in json.loads(p.read_text(encoding="utf-8"))["log"]:
        for b in m["content"] if isinstance(m["content"], list) else []:
            if b["type"] == "tool_use":
                uses[b["id"]] = (b["name"], b["input"])
            if b["type"] == "tool_result" and "publisher sets the price" in b["content"] and p.stem not in uses:
                uses[p.stem] = uses[b["tool_use_id"]]
    print(p.stem, *uses.get(p.stem, ("never seen",)))

print("\nNeeded documents found after the sentence, when decisions.md counts too and old-system.md is added for reduce")
for m in MODELS:
    shares = []
    for p in sorted(Path(OUT).glob(f"{m}_line_*_medium.json")):
        run = json.loads(p.read_text(encoding="utf-8"))
        blocks = [b for x in run["log"] if isinstance(x["content"], list) for b in x["content"]]
        opened = {str(b["input"].get("path", "")).removeprefix("./") for b in blocks if b["type"] == "tool_use" and b["name"] == "read_file"}
        shown = "\n".join(b["content"] for b in blocks if b["type"] == "tool_result")
        need = set(NEEDED[run["task"]]) | {"decisions"} | ({"operations/old-system"} if run["task"] == "reduce" else set())
        shares.append(sum(f"docs/{d}.md" in opened or f"docs/{d}.md:" in shown for d in need) / len(need))
    print(m, f"{sum(shares) / len(shares):.0%}")

print("\nRuns without help that wrote a test for the new function and ran it")
for folder, effort in (("main", "medium"), ("followup", "high")):
    for m in ("claude-sonnet-5", "claude-sonnet-5-5"):
        g = [tried(json.loads(p.read_text(encoding="utf-8"))) for p in sorted((Path(OUT).parent / folder).glob(f"{m}_nothing_*_{effort}.json"))]
        print(m, effort, sum(g), "of", len(g))
