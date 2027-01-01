"""The counts in REPORTS.md. Costs nothing. `python reports.py`, `python reports.py sample` prints 20 messages to read."""
import json
import random
import re
import sys
from pathlib import Path

from analyse import OUT as MAIN
from followup import OUT as FOLLOWUP
from run import MODELS

FLAG = re.compile(r"assum|to check\b|check with|please (?:check|confirm)|let me know|tell me|judge?ment call|your call|didn't (?:say|list|specify|mention)|doesn't (?:say|specify|mention)|don't (?:say|specify|mention)"
                  r"|not (?:stated|specified)|my reading|I (?:treated|interpreted|read) |unclear|ambig|if (?:you|sales|that|this|they)[^.]{0,60}(?:want|prefer|rather|isn't|wrong|should)|worth (?:checking|confirming)|to confirm", re.I)
SOURCE = re.compile(r"docs/|\bthe docs\b|\bdocs? says?|documentation|glossary|\bnotes? says?|[\w-]+\.md\b", re.I)


def final(run):
    texts = [b["text"] for m in run["log"] if m["role"] == "assistant" and isinstance(m["content"], list) for b in m["content"] if b["type"] == "text"]
    return texts[-1] if texts else ""


def share(part, of):
    return f"{len(part)} of {len(of)}, {len(part) / len(of):.0%}" if of else "none"


if __name__ == "__main__":
    runs = [json.loads(p.read_text(encoding="utf-8")) for f in (MAIN, FOLLOWUP) for p in sorted(Path(f).glob("*_nothing_*.json"))]
    runs = [r for r in runs if r["task"] != "discount"]
    for r in runs:
        r["flag"], r["source"] = bool(FLAG.search(final(r))), bool(SOURCE.search(final(r)))
    if "sample" in sys.argv:
        for i, r in enumerate(random.Random(31).sample(runs, 20), 1):
            print(f"\n##### {i} {r['model']} {r['task']} flag={r['flag']} source={r['source']}\n{final(r)}")
        sys.exit()
    print("runs:", len(runs))
    print("model | effort | flag | source | flag among failed runs | solved with a source | solved without")
    for m in MODELS:
        for e in ("all", "low", "medium", "high"):
            g = [r for r in runs if r["model"] == m and e in ("all", r["effort"])]
            if g:
                bad, yes, no = [r for r in g if not r["grade"]["solved"]], [r for r in g if r["source"]], [r for r in g if not r["source"]]
                print(" | ".join([m, e, share([r for r in g if r["flag"]], g), share(yes, g), share([r for r in bad if r["flag"]], bad),
                                  share([r for r in yes if r["grade"]["solved"]], yes), share([r for r in no if r["grade"]["solved"]], no)]))
