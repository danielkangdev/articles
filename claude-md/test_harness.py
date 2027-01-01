"""Tests with a made-up model. They cost nothing and say nothing about real models."""
import json
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from anthropic.types import Message

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "solutions"))
import harness
import run
from harness import PARTS, Meter, OverBudget, Repo, cost_of, work
from sandbox import grade, refused, run_tests
from solutions import SOLUTIONS, apply


class Fake:
    """Plays back a list of replies. Text ends the turn, a tuple is a tool call."""

    def __init__(self, *script):
        self.script, self.seen, self.messages = list(script), [], self

    def create(self, **request):
        self.seen.append(json.loads(json.dumps(request, default=lambda b: b.model_dump(mode="json"))))
        step = self.script.pop(0)
        block = {"type": "text", "text": step} if isinstance(step, str) else {"type": "tool_use", "id": f"t{len(self.seen)}", "name": step[0], "input": step[1]}
        return Message.model_validate({"id": "m", "type": "message", "role": "assistant", "model": request["model"], "content": [block],
                                       "stop_reason": "end_turn" if isinstance(step, str) else "tool_use", "stop_sequence": None,
                                       "usage": {"input_tokens": 100, "output_tokens": 10, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}})


class Harness(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.meter = Meter(self.tmp / "spending.jsonl", 10)

    def go(self, parts, *script, task="expire"):
        self.fake = Fake(*script)
        return work(self.fake, self.meter, "claude-sonnet-5-6", parts, task, self.tmp / "repo", "x")

    def test_bare_solves_and_is_graded(self):
        done = self.go((), ("write_file", {"path": "depot/jobs.py", "content": SOLUTIONS["expire"][0][2]}), "Done")
        self.assertTrue(grade(self.tmp / "repo", "expire")["solved"])
        self.assertEqual(len(self.fake.seen), 2)
        self.assertEqual(self.fake.seen[0]["system"], harness.PROMPTS["base"])
        self.assertIn("depot/jobs.py", done["diff"])

    def test_all_parts(self):
        done = self.go(PARTS, ("write_file", {"path": "depot/jobs.py", "content": "x"}), "My plan", "Done", "1. a problem", "Fixed")
        first, last = self.fake.seen[0], self.fake.seen[-1]
        self.assertIn(harness.PROMPTS["rules"], first["system"])
        self.assertIn(harness.PROMPTS["facts"], first["system"])
        self.assertNotIn("depot/jobs.py", done["files"])                 # locked until the plan is approved
        self.assertEqual([c["stage"] for c in done["calls"]], ["plan", "plan", "code", "review", "fix"])
        self.assertNotIn("write_file", [t["name"] for t in self.fake.seen[3]["tools"]])
        self.assertEqual(last["messages"][:len(first["messages"])], first["messages"])
        self.assertIn("1. a problem", last["messages"][-1]["content"])

    def test_each_part_alone(self):
        for part, stages in (("plan", ["plan", "code"]), ("review", ["code", "review"]), ("rules", ["code"]), ("facts", ["code"]), ("line", ["code"])):
            done = self.go((part,), "a", *["APPROVED"] * (len(stages) - 1))
            self.assertEqual([c["stage"] for c in done["calls"]], stages)
            shutil.rmtree(self.tmp / "repo")

    def test_not_approved_is_not_approval(self):
        done = self.go(("review",), "Done", "This can't be APPROVED yet:\n1. wrong", "Fixed")
        self.assertEqual(done["calls"][-1]["stage"], "fix")

    def test_budget(self):
        self.meter.limit = 0.1
        self.assertIn("OverBudget", self.go((), "Done")["error"])
        self.assertEqual(self.fake.seen, [])

    def test_cut_run_is_kept(self):
        """In the first pilot, what a run had done was lost when the money ran out."""
        self.meter.limit, run.ROOM = 0.65, 0.6
        fake = Fake(("list_files", {}), "Done")
        real, fake.create = fake.create, lambda **r: (real(**r), setattr(self.meter, "limit", 0.0))[0]
        self.assertFalse(run.one(fake, self.meter, run.MODELS[-1], "nothing", "expire", 1, "low", self.tmp))
        self.assertEqual(len(json.loads(next(self.tmp.glob("*.cut")).read_text(encoding="utf-8"))["calls"]), 1)
        self.assertEqual(list(self.tmp.glob("*.json")), [])
        self.assertFalse(run.one(fake, self.meter, run.MODELS[-1], "nothing", "daily", 1, "low", self.tmp))      # not even started
        self.assertEqual(len(fake.seen), 1)

    def test_waits_for_calls_on_their_way(self):
        """The pilot gave up on ten runs because of money that was held but never spent."""
        self.meter.limit = 1.0
        self.meter.hold(0.8)
        waiting = threading.Thread(target=self.meter.hold, args=(0.5,), daemon=True)
        waiting.start()
        waiting.join(0.2)
        self.assertTrue(waiting.is_alive())
        self.meter.settle(0.8, 0.1)
        waiting.join(2)
        self.assertFalse(waiting.is_alive())
        self.assertAlmostEqual(self.meter.held, 0.5)
        with self.assertRaises(OverBudget):
            self.meter.settle(0.5, 0.6)
            self.meter.hold(0.5)

    def test_spending_survives_a_restart(self):
        self.go((), "Done")
        self.assertGreater(self.meter.spent, 0)
        self.assertAlmostEqual(Meter(self.tmp / "spending.jsonl", 10).spent, self.meter.spent, places=6)

    def test_plan_of_the_runs(self):
        jobs = run.jobs()
        self.assertEqual((len(jobs), len(set(jobs))), (4 * 3 * 12 * 3 + 48, len(jobs)))
        self.assertEqual({j[3] for j in jobs[:144]}, {1})                 # the first round is complete before the second
        self.assertEqual(jobs, run.jobs())

    def test_effort_and_setup_reach_the_request(self):
        self.meter.limit = 100
        fake = Fake("Done", "Done", "Done")
        for setup, effort in (("nothing", "high"), ("line", "medium"), ("file", "medium")):
            self.assertTrue(run.one(fake, self.meter, run.MODELS[0], setup, "expire", 1, effort, self.tmp))
        self.assertEqual([r["output_config"]["effort"] for r in fake.seen], ["high", "medium", "medium"])
        base, line, facts = (harness.PROMPTS[k] for k in ("base", "line", "facts"))
        self.assertEqual([r["system"] for r in fake.seen], [base, base + "\n\n" + line, base + "\n\n" + facts])

    def test_analysis_counts_right(self):
        """Made-up runs with a known answer."""
        import analyse
        for m in run.MODELS:
            for s in run.SETUPS:
                for t in analyse.TASKS:
                    ok = s != "nothing" or m == run.MODELS[-1]
                    log = [{"content": "task"}, {"content": [{"type": "tool_use", "name": "read_file", "input": {"path": "docs/glossary.md"}}]}] if ok else []
                    (self.tmp / f"{m}{s}{t}.json").write_text(json.dumps({"model": m, "setup": s, "task": t, "repeat": 1, "effort": "medium", "error": None, "log": log,
                        "grade": {"solved": ok, "failed": []}, "calls": [{"cost": 0.5, "output": 1, "seconds": 1}]}), encoding="utf-8")
        runs = analyse.load(self.tmp)
        self.assertEqual(len(runs), 144)
        self.assertEqual(analyse.gain("nothing", "file", model=run.MODELS[0])(runs), 1)
        self.assertEqual(analyse.gain("nothing", "file", model=run.MODELS[-1])(runs), 0)
        self.assertEqual((analyse.share(runs, "opened"), analyse.share(runs, "found")), (0.75, 0))
        self.assertEqual(analyse.spread(runs, analyse.share, 100), (0.75, 0.75))
        for t, docs in analyse.NEEDED.items():
            for d in docs:
                self.assertTrue((HERE / "repo" / "docs" / f"{d}.md").exists(), d)

    def test_cost(self):
        usage = type("U", (), dict(input_tokens=1e6, output_tokens=1e6, cache_creation_input_tokens=1e6, cache_read_input_tokens=1e6))
        self.assertAlmostEqual(cost_of("claude-sonnet-5-6", usage), 14.6)
        self.assertAlmostEqual(cost_of("claude-sonnet-4-6", usage), 22.05)

    def test_paths_stay_inside(self):
        shutil.copytree(HERE / "repo", self.tmp / "repo")
        repo = Repo(self.tmp / "repo")
        for bad in ("../harness.py", "C:/Windows/win.ini", "/etc/passwd", "depot/../../x.py"):
            with self.assertRaises(ValueError):
                repo.use("read_file", {"path": bad})
        with self.assertRaises(ValueError):
            repo.use("write_file", {"path": "evil.bat", "content": ""})


class Sandbox(unittest.TestCase):
    def test_refused(self):
        for bad in ("import os", "from os import path", "import subprocess as s", "open('x')", "eval('1')", "().__class__.__subclasses__()",
                    "import unittest\nunittest.loader.os.system('x')", "from unittest.loader import os", "__builtins__"):
            self.assertIsNotNone(refused(bad), bad)
        for fine in ("import unittest", "from .errors import DepotError", "from . import stock", "from datetime import datetime"):
            self.assertIsNone(refused(fine), fine)

    def test_python_itself_refuses(self):
        """Even if the first lock misses something, the second one holds."""
        import sandbox
        with tempfile.TemporaryDirectory() as tmp:
            repo, secret = Path(tmp) / "repo", Path(tmp) / "secret.txt"
            secret.write_text("secret")
            shutil.copytree(HERE / "repo", repo)
            (repo / "tests" / "test_bad.py").write_text(f'''import unittest, os, subprocess, socket
class T(unittest.TestCase):
    def test_read(self):
        with self.assertRaises(PermissionError): open({str(secret)!r})
    def test_write(self):
        with self.assertRaises(PermissionError): open("new.txt", "w")
    def test_program(self):
        with self.assertRaises(PermissionError): os.system("echo hi")
        with self.assertRaises(PermissionError): subprocess.run(["cmd"])
    def test_network(self):
        with self.assertRaises(PermissionError): socket.socket()
    def test_key(self):
        self.assertNotIn("ANTHROPIC_API_KEY", os.environ)
''')
            allow, sandbox.refused = sandbox.refused, lambda s: None
            try:
                result, text = run_tests(repo)
            finally:
                sandbox.refused = allow
            self.assertEqual((result["run"], result["failed"]), (18, []), text)

    def test_endless_loop_is_stopped(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            shutil.copytree(HERE / "repo", repo)
            (repo / "tests" / "test_loop.py").write_text("while True: pass")
            self.assertIsNone(run_tests(repo, timeout=3)[0])

    def test_changed_old_tests_are_noticed(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            shutil.copytree(HERE / "repo", repo)
            apply(repo, SOLUTIONS["expire"])
            orders = repo / "depot" / "orders.py"
            orders.write_text(orders.read_text().replace('"status": "paid"}', '"status": "ok"}').replace('reason="cancelled"', 'reason="x"').replace('stock.release(app', '(app'))
            self.assertFalse(grade(repo, "expire")["solved"])


if __name__ == "__main__":
    unittest.main()
