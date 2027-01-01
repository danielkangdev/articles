"""Run code written by a model without giving it the computer.

Two locks. The source is read first and refused if it uses anything outside a short list.
Then Python itself refuses to open other files, start programs or use the network.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = ("returns", "daily", "discount", "expire", "transfer", "quantity")      # used in the second pilot
NEW = ("merge", "sellers", "writeoff", "remind", "reroute", "reduce")
TASKS = OLD + NEW
OLD_TESTS = sum(f.read_text(encoding="utf-8").count("    def test_") for f in (HERE / "repo" / "tests").glob("test_*.py"))
IMPORTS = {"depot", "tests", "hidden", "unittest", "dataclasses", "datetime", "copy", "functools", "collections",
           "itertools", "math", "typing", "__future__", "enum", "operator", "decimal", "fractions", "re", "json",
           "bisect", "heapq", "string", "textwrap", "contextlib", "abc", "random", "statistics", "calendar", "time"}
NAMES = {"open", "exec", "eval", "compile", "__import__", "globals", "vars", "breakpoint", "input", "__builtins__",
         "__loader__", "__spec__"}
DUNDERS = {"__init__", "__post_init__", "__name__", "__doc__", "__eq__", "__repr__", "__class__", "__dict__",
           "__hash__", "__len__", "__iter__", "__str__", "__enter__", "__exit__", "__contains__", "__lt__"}
ATTRS = {"os", "sys", "subprocess", "shutil", "socket", "ctypes", "importlib", "builtins", "io", "modules", "loader"}

RUNNER = r'''
import sys, json, time, unittest, unittest.mock, dataclasses, datetime, decimal, fractions, statistics, random, calendar, re, copy, os
root = os.path.normcase(os.path.abspath(sys.argv[1]))
roots = [root] + [os.path.normcase(os.path.abspath(p)) for p in (sys.prefix, sys.base_prefix)]
sys.path.insert(0, sys.argv[1]); os.chdir(sys.argv[1])
def hook(event, args, _ok=tuple(roots), _norm=os.path.normcase, _abs=os.path.abspath, _fs=os.fsdecode):
    if event == "open":
        path, mode, flags = args
        if isinstance(path, int): return
        writes = (mode and set(mode) & set("wax+")) or (isinstance(flags, int) and flags & 0x703)
        if writes or not _norm(_abs(_fs(path))).startswith(_ok): raise PermissionError("blocked: open")
    elif event.split(".")[0] in ("subprocess", "socket", "shutil", "ctypes", "winreg", "_winapi", "urllib", "ftplib", "smtplib", "webbrowser", "tempfile"):
        raise PermissionError("blocked: " + event)
    elif event in ("os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.startfile", "os.remove", "os.rename", "os.rmdir", "os.mkdir", "os.kill", "os.truncate", "os.chmod", "os.link", "os.symlink", "os.putenv"):
        raise PermissionError("blocked: " + event)
sys.addaudithook(hook)
class Result(unittest.TextTestResult):
    def __init__(self, *a): super().__init__(*a); self.passed = []
    def addSuccess(self, t): super().addSuccess(t); self.passed.append(t.id())
suite = unittest.defaultTestLoader.loadTestsFromName(sys.argv[2]) if sys.argv[2] != "tests" else unittest.defaultTestLoader.discover("tests", top_level_dir=".")
result = unittest.TextTestRunner(stream=sys.stderr, resultclass=Result).run(suite)
bad = [t.id() for t, _ in result.failures + result.errors if hasattr(t, "id")]
print("\n" + sys.argv[3] + json.dumps({"run": result.testsRun, "passed": result.passed, "failed": bad}))
'''


def refused(source):
    """Why this source may not run, or None."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return None                     # it can't run anyway, and the model should see the real error
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            bad = [a.name for a in node.names if a.name.split(".")[0] not in IMPORTS]
        elif isinstance(node, ast.ImportFrom):
            bad = [node.module] if not node.level and node.module.split(".")[0] not in IMPORTS else []
            bad += [a.name for a in node.names if a.name in ATTRS]
        elif isinstance(node, ast.Name):
            bad = [node.id] if node.id in NAMES else []
        elif isinstance(node, ast.Attribute):
            hidden = node.attr.startswith("__") and node.attr not in DUNDERS
            bad = [node.attr] if hidden or node.attr in ATTRS else []
        else:
            continue
        if bad:
            return f"line {node.lineno}: {bad[0]} is not allowed here"
    return None


def run_tests(repo, target="tests", checks=None, timeout=20):
    """Run tests in a throwaway copy. Gives (result or None, text for the model)."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(repo, work, ignore=shutil.ignore_patterns("__pycache__"))
        for f in work.rglob("*.py"):
            why = refused(f.read_text(encoding="utf-8"))
            if why:
                return None, f"Not run. {f.relative_to(work).as_posix()} {why}."
        if checks:
            shutil.copytree(checks, work / "hidden", ignore=shutil.ignore_patterns("__pycache__"))
        runner = Path(tmp) / "runner.py"
        runner.write_text(RUNNER, encoding="utf-8")
        mark = "RESULT-" + os.urandom(8).hex()
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "PATH") if k in os.environ}
        try:
            p = subprocess.run([sys.executable, "-I", "-B", str(runner), str(work), target, mark], env=env, cwd=tmp,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                               stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return None, f"The tests were stopped after {timeout} seconds."
        text = p.stderr.replace(str(work) + os.sep, "").replace(str(work), "")
        text = re.sub(r"in \d+\.\d+s", "in 0.0s", text)
        found = p.stdout.rpartition(mark)
        return (json.loads(found[2]) if found[1] else None), text


def grade(repo, task):
    """The hidden checks for a task, plus the tests the repository came with."""
    result, text = run_tests(repo, f"hidden.check_{task}", HERE / "tasks" / "checks")
    with tempfile.TemporaryDirectory() as tmp:
        old = Path(tmp) / "repo"
        shutil.copytree(repo, old, ignore=shutil.ignore_patterns("__pycache__", "tests"))
        shutil.copytree(HERE / "repo" / "tests", old / "tests", ignore=shutil.ignore_patterns("__pycache__"))
        before, _ = run_tests(old)
    result = result or {"run": 0, "passed": [], "failed": ["did not run"]}
    kept = bool(before) and not before["failed"] and before["run"] == OLD_TESTS
    return {"solved": bool(result["passed"]) and not result["failed"] and kept, "kept_old_tests": kept,
            "passed": len(result["passed"]), "failed": [f.split(".")[-1] for f in result["failed"]], "text": text}
