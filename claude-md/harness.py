"""A small coding agent whose parts can be switched off one at a time.

Parts: plan (write a plan first), review (a second agent reads the result, then one round of fixes),
rules (how to work), facts (what is special about this project), line (one sentence: read the docs first).
"""
import difflib
import json
import os
import re
import shutil
import threading
import time
from pathlib import Path

import anthropic

from sandbox import run_tests

HERE = Path(__file__).resolve().parent
PARTS = ("plan", "review", "rules", "facts")          # the full harness of the pilots
PROMPTS = {p.stem: p.read_text(encoding="utf-8").strip() for p in (HERE / "prompts").glob("*.md")}
# Dollars per million tokens: input, cache write (5 minutes), cache read, output. Pricing page, 31 December 2026.
PRICES = {"claude-sonnet-4-6": (3, 3.75, 0.30, 15), "claude-sonnet-5": (2, 2.50, 0.20, 10),
          "claude-sonnet-5-5": (2, 2.50, 0.10, 10), "claude-sonnet-5-6": (2, 2.50, 0.10, 10)}
MAX_TOKENS, MAX_CALLS, EFFORT = 16_000, 60, "medium"


def tool(name, description, **fields):
    return {"name": name, "description": description, "input_schema": {
        "type": "object", "properties": {k: {"type": "string", "description": v} for k, v in fields.items()},
        "required": list(fields), "additionalProperties": False}}


READ = [tool("list_files", "List every file in the repository."),
        tool("read_file", "Read a whole file.", path="Path from the top of the repository."),
        tool("search", "Find lines in all files that match a regular expression.", pattern="Python regular expression."),
        tool("run_tests", "Run all tests in tests/ with unittest. Code can only import the standard library's basic modules "
             "and can't open files, start programs or use the network.")]
WRITE = [tool("edit_file", "Replace one piece of text in a file. The old text must appear exactly once.",
              path="Path from the top of the repository.", old="Text to replace.", new="Text to put there."),
         tool("write_file", "Create a file, or replace all of it.", path="Path from the top of the repository.",
              content="The whole file.")]


class OverBudget(Exception):
    pass


class Meter:
    """Counts every dollar, on disk, and refuses a call that could go over the limit."""

    def __init__(self, path, limit):
        self.path, self.limit, self.lock, self.held = path, limit, threading.Condition(), 0.0
        lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        self.spent = sum(json.loads(l)["cost"] for l in lines)

    def hold(self, worst):
        with self.lock:
            while self.held and self.spent + self.held + worst > self.limit:
                self.lock.wait()            # calls on their way usually cost far less than they hold
            if self.spent + worst > self.limit:
                raise OverBudget(f"${self.spent:.2f} spent, the next call could go over ${self.limit:.2f}")
            self.held = round(self.held + worst, 9)

    def settle(self, worst, cost, **note):
        with self.lock:
            self.held = max(0.0, round(self.held - worst, 9))
            self.spent += cost
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"cost": round(cost, 6), **note}) + "\n")
            self.lock.notify_all()


def cost_of(model, u):
    p = PRICES[model]
    return (u.input_tokens * p[0] + (u.cache_creation_input_tokens or 0) * p[1]
            + (u.cache_read_input_tokens or 0) * p[2] + u.output_tokens * p[3]) / 1e6


def call(client, meter, run_id, request):
    """One request. Busy servers are tried again, and a lost connection counts as fully paid."""
    worst = (len(json.dumps(request, default=lambda b: b.model_dump(mode="json"))) / 2.5 * PRICES[request["model"]][1]
             + request["max_tokens"] * PRICES[request["model"]][3]) / 1e6
    for wait in (5, 15, 45, 90, None):
        meter.hold(worst)
        paid = 0.0
        try:
            reply = client.messages.create(**request)
            paid = cost_of(request["model"], reply.usage)
            return reply, paid
        except anthropic.APIConnectionError:
            paid = worst
            if wait is None:
                raise
        except anthropic.APIStatusError as e:
            if wait is None or not (e.status_code == 429 or e.status_code >= 500):
                raise
        finally:
            meter.settle(worst, paid, run=run_id, model=request["model"])
        time.sleep(wait)


class Repo:
    def __init__(self, root):
        self.root = Path(root).resolve()

    def path(self, name):
        p = (self.root / name).resolve()
        if not p.is_relative_to(self.root) or p == self.root:
            raise ValueError("that path is outside the repository")
        return p

    def files(self):
        return sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*")
                      if p.is_file() and "__pycache__" not in p.parts)

    def contents(self):
        return {f: (self.root / f).read_text(encoding="utf-8") for f in self.files()}

    def use(self, name, args):
        if name == "list_files":
            return "\n".join(self.files())
        if name == "read_file":
            return self.path(args["path"]).read_text(encoding="utf-8") or "(empty file)"
        if name == "search":
            found = [f"{f}:{n}: {line}" for f, text in self.contents().items()
                     for n, line in enumerate(text.splitlines(), 1) if re.search(args["pattern"], line)]
            return "\n".join(found[:100]) or "Nothing found."
        if name == "run_tests":
            return run_tests(self.root)[1][-6000:]
        path = self.path(args["path"])
        if path.suffix not in (".py", ".md"):
            raise ValueError("only .py and .md files can be written")
        if name == "write_file":
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(args["content"], encoding="utf-8", newline="\n")
            return "Written."
        text = path.read_text(encoding="utf-8")
        if text.count(args["old"]) != 1:
            raise ValueError(f"the old text appears {text.count(args['old'])} times, it must appear once")
        path.write_text(text.replace(args["old"], args["new"]), encoding="utf-8", newline="\n")
        return "Edited."


def diff(before, after):
    out = []
    for f in sorted(set(before) | set(after)):
        out += difflib.unified_diff(before.get(f, "").splitlines(), after.get(f, "").splitlines(), f"a/{f}", f"b/{f}", lineterm="")
    return "\n".join(out)


class Agent:
    """One conversation. It only ever grows, so the cache and the thinking stay valid."""

    def __init__(self, client, meter, run, name, model, system, repo, tools, effort):
        self.client, self.meter, self.run, self.name = client, meter, run, name
        self.repo, self.tools, self.messages = repo, tools, []
        self.request = {"model": model, "max_tokens": MAX_TOKENS, "system": system, "tools": tools,
                        "thinking": {"type": "adaptive"}, "output_config": {"effort": effort},
                        "cache_control": {"type": "ephemeral"}}

    def say(self, text, stage, locked=False):
        """Send a message and keep going until the model stops using tools. Gives its last text."""
        self.messages.append({"role": "user", "content": text})
        self.run["log"].append({"agent": self.name, "stage": stage, "role": "user", "content": text})
        while True:
            if len(self.run["calls"]) >= MAX_CALLS:
                raise RuntimeError("too many calls")
            started = time.time()
            reply, paid = call(self.client, self.meter, self.run["id"], {**self.request, "messages": self.messages})
            u = reply.usage
            self.run["calls"].append({"agent": self.name, "stage": stage, "cost": paid, "input": u.input_tokens,
                                      "cache_write": u.cache_creation_input_tokens or 0, "cache_read": u.cache_read_input_tokens or 0,
                                      "output": u.output_tokens, "seconds": round(time.time() - started, 1),
                                      "stop": reply.stop_reason, "model": reply.model, "message": reply.id})
            self.run["log"].append({"agent": self.name, "stage": stage, "role": "assistant",
                                    "content": [b.model_dump(mode="json", exclude_none=True) for b in reply.content]})
            self.messages.append({"role": "assistant", "content": reply.content})
            if reply.stop_reason == "end_turn":
                return "\n".join(b.text for b in reply.content if b.type == "text").strip()
            if reply.stop_reason != "tool_use":
                raise RuntimeError(f"stopped: {reply.stop_reason}")
            results = [self.answer(b, locked) for b in reply.content if b.type == "tool_use"]
            self.messages.append({"role": "user", "content": results})
            self.run["log"].append({"agent": self.name, "stage": stage, "role": "tools", "content": results})

    def answer(self, block, locked):
        try:
            if block.name not in [t["name"] for t in self.tools]:
                raise ValueError("there is no such tool")
            if locked and block.name in ("edit_file", "write_file"):
                raise ValueError("no changes before the plan is approved")
            text, error = self.repo.use(block.name, block.input), False
        except (ValueError, KeyError, TypeError, OSError, re.error) as e:
            text, error = f"Error: {str(e).replace(str(self.repo.root), '.')}", True
        return {"type": "tool_result", "tool_use_id": block.id, "content": text, "is_error": error}


def work(client, meter, model, parts, task, folder, run_id, effort=EFFORT):
    """Do one task with some parts of the harness. The repository is left in `folder`."""
    shutil.copytree(HERE / "repo", folder, ignore=shutil.ignore_patterns("__pycache__"))
    repo, run = Repo(folder), {"id": run_id, "model": model, "parts": list(parts), "task": task, "effort": effort,
                               "calls": [], "log": [], "error": None, "review": None}
    before, ask = repo.contents(), (HERE / "tasks" / f"{task}.md").read_text(encoding="utf-8").strip()
    facts = [PROMPTS["facts"]] if "facts" in parts else []
    system = "\n\n".join([PROMPTS["base"]] + ([PROMPTS["line"]] if "line" in parts else [])
                         + ([PROMPTS["rules"]] if "rules" in parts else []) + facts)
    try:
        coder = Agent(client, meter, run, "coder", model, system, repo, READ + WRITE, effort)
        if "plan" in parts:
            coder.say(f"{ask}\n\n{PROMPTS['plan']}", "plan", locked=True)
            coder.say(PROMPTS["go"], "code")
        else:
            coder.say(ask, "code")
        run["before_review"] = repo.contents()
        if "review" in parts:
            reviewer = Agent(client, meter, run, "reviewer", model, "\n\n".join([PROMPTS["reviewer"]] + facts), repo, READ, effort)
            run["review"] = reviewer.say(f"# Task\n\n{ask}\n\n# Changes\n\n{diff(before, repo.contents())}", "review")
            if not re.search(r"\bAPPROVED\W*$", run["review"]):
                coder.say(f"{PROMPTS['fix']}\n\n{run['review']}", "fix")
    except (OverBudget, RuntimeError, anthropic.APIError) as e:
        run["error"] = f"{type(e).__name__}: {e}"[:500]
    run["files"], run["diff"] = repo.contents(), diff(before, repo.contents())
    return run
