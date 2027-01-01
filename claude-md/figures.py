"""Draws the article's figures from the saved runs. Costs nothing. `python figures.py`"""
import json
from pathlib import Path

from analyse import OUT, load, pick, share
from followup import OUT as FOLLOWUP
from reports import FLAG, SOURCE, final
from run import HERE, MODELS, SETUPS

NAMES = {"claude-sonnet-4-6": "Sonnet 4.6", "claude-sonnet-5": "Sonnet 5", "claude-sonnet-5-5": "Sonnet 5.5", "claude-sonnet-5-6": "Sonnet 5.6"}
INK, SOFT, GRID = "#191919", "#666666", "#e6e6e6"
W, H, LEFT, TOP, BOTTOM = 760, 380, 46, 84, 330
BAR, GAP = 40, 2


def text(x, y, s, size=13, fill=INK, anchor="start", weight="normal"):
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def bars(title, described, series):
    """series: [(name, color, [share for each model])]"""
    y = lambda v: BOTTOM - v * (BOTTOM - TOP)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{described}" '
           'font-family="-apple-system, Segoe UI, Helvetica, Arial, sans-serif">',
           f'<rect width="{W}" height="{H}" fill="#ffffff"/>', text(LEFT, 26, title, 16, weight="600")]
    x = LEFT
    for name, color, _ in series:
        out += [f'<rect x="{x:g}" y="42" width="12" height="12" rx="2" fill="{color}"/>', text(x + 18, 52.5, name, 13, SOFT)]
        x += 18 + 6.9 * len(name) + 26
    for v in (0, .25, .5, .75, 1):
        out += [f'<line x1="{LEFT}" x2="{W - 10}" y1="{y(v):g}" y2="{y(v):g}" stroke="{SOFT if v == 0 else GRID}" stroke-width="1"/>',
                text(LEFT - 8, y(v) + 4, f"{v:.0%}", 12, SOFT, "end")]
    group = (W - 10 - LEFT) / len(MODELS)
    for i, m in enumerate(MODELS):
        start = LEFT + i * group + (group - len(series) * BAR - (len(series) - 1) * GAP) / 2
        for k, (_, color, values) in enumerate(series):
            x, top, v = start + k * (BAR + GAP), y(values[i]), values[i]
            if v:
                r = min(4, BOTTOM - top)
                out.append(f'<path d="M{x:g} {BOTTOM}V{top + r:g}Q{x:g} {top:g} {x + r:g} {top:g}H{x + BAR - r:g}Q{x + BAR:g} {top:g} {x + BAR:g} {top + r:g}V{BOTTOM}Z" fill="{color}"/>')
            out.append(text(x + BAR / 2, top - 6, f"{v:.0%}", 12.5, INK, "middle"))
        out.append(text(LEFT + (i + .5) * group, BOTTOM + 24, NAMES[m], 14, INK, "middle"))
    return "\n".join(out + ["</svg>\n"])


def told(pattern):
    """Share of final messages that the pattern matches, for each model. See reports.py."""
    runs = [json.loads(p.read_text(encoding="utf-8")) for f in (OUT, FOLLOWUP) for p in sorted(Path(f).glob("*_nothing_*.json"))]
    runs = [r for r in runs if r["task"] != "discount"]
    return [sum(bool(pattern.search(final(r))) for r in runs if r["model"] == m) / sum(r["model"] == m for r in runs) for m in MODELS]


def main():
    runs = pick(load(), effort="medium")
    of = lambda setup, field="solved": [share(pick(runs, model=m, setup=setup), field) for m in MODELS]
    folder = HERE / "figures"
    folder.mkdir(exist_ok=True)
    say = lambda series: "; ".join(f"{n}: " + ", ".join(f"{NAMES[m]} {v:.0%}" for m, v in zip(MODELS, vs)) for n, _, vs in series)
    for file, title, series in (
            ("solved.svg", "Runs solved at medium effort, 36 for each bar",
             [("No help", "#257de0", of("nothing")), ("One sentence: read the documentation", "#f47230", of("line")), ("The whole file", "#00b894", of("file"))]),
            ("reports.svg", "Final messages without help, all tasks but the discount, every effort level",
             [("Flags something as assumed, open or to be checked", "#f47230", told(FLAG)), ("Names a document as a source", "#6a4ce2", told(SOURCE))])):
        (folder / file).write_text(bars(title, f"{title}. {say(series)}", series), encoding="utf-8", newline="\n")
        print(file, say(series))


if __name__ == "__main__":
    main()
