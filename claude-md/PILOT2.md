# Second pilot: written before its first paid call

The first pilot was too easy: the newest model solved everything with a bare harness. The tasks were allowed to change once. This is that change. The first version is in `v1/`, and its results stay in `results/pilot`.

**What changed.** The project is larger. Its rules are spread over 25 documents, some only in meeting notes. Each task touches more of them. The right answer and 71 wrong or empty ones were graded correctly before this was run. No model saw the new tasks before this file was written.

**Runs.** One at a time, in this order, until $3.00 is gone (separate from the first pilot):
1. `claude-sonnet-5-6`, bare, 6 tasks
2. `claude-sonnet-4-6`, bare, 6 tasks
3. `claude-sonnet-5-6`, full, 6 tasks

Everything else is as in `PILOT.md`: effort `medium`, one repeat, the same four parts.

**What decides.**
- If `claude-sonnet-5-6` with a bare harness solves at most 4 of 6, and at least one of the 12 bare runs is solved, the tasks are hard enough and the real experiment can measure success.
- If it solves 5 or 6, success is not measured. The tasks are not changed again.

**What this can't show.** Six runs a setup can't show that one model or one harness is better.

---

# Result, added after the last run

| Model | Setup | Solved | Cost of a run |
|---|---|---|---|
| `claude-sonnet-5-6` | bare | 6 of 6 | $0.102 |
| `claude-sonnet-4-6` | bare | 1 of 6 | $0.222 |
| `claude-sonnet-5-6` | full | 2 of 2 | $0.300 |

The other four full runs were not started because less than $0.60 was left. Spent: $2.54.

By the rule above, whether the parts help the newest model solve more is not measured, and these tasks are not changed again.

Not planned, seen afterwards: the newest model opened `docs/decisions.md` in 6 of 6 bare runs and found most of the other documents by searching. The oldest opened no document in 5 of 6 runs and one in the sixth. All five of its failed runs were read by hand, and all are real mistakes. This is a new idea that needs new runs. These runs don't prove it.
