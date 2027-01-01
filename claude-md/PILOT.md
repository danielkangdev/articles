# Pilot: written before the first paid call

**Question.** Is there enough of a difference between a full harness and a bare one to justify the real experiment?

**Runs.** 6 tasks × 2 setups × 2 models × 1 repeat = 24.
- Models: `claude-sonnet-5-6` (newest) first, then `claude-sonnet-4-6` (oldest). Effort `medium` on both, adaptive thinking.
- `full`: plan, review, rules and facts. `bare`: none of them, only the tools and the task.
- Every fact in `prompts/facts.md` can also be found in `repo/docs/decisions.md`, so the bare agent can learn it by reading.

**What counts.** A run is solved when every hidden check for its task passes and the six tests that came with the repository still pass. Cost is computed from the token counts in each reply and the prices on Anthropic's pricing page on 31 December 2026.

**Go on** only if both are true:
1. On `claude-sonnet-5-6`, the full harness costs at least 20% more than the bare one, over all six tasks together.
2. The tasks are neither too easy nor too hard: of the 24 runs, at least 4 and at most 20 are solved.

**Stop** if 1 fails. If 2 fails, the tasks may be changed once, and the pilot runs again within the same $3.

**What this can't show.** One repeat can't show that a part helps or hurts. More steps almost always cost more, so passing 1 is the minimum and not a finding.

**Money.** At most $3.00, enforced in `harness.py` before each call.

---

**Added during the pilot, after the 12 runs on `claude-sonnet-5-6` and 2 on `claude-sonnet-4-6`.** The budget guard held money for calls on their way and gave up on ten runs too early. They had cost about $0.71 and were not saved. The guard now waits. With $0.61 left, both setups on the oldest model no longer fit, so only its four missing `bare` runs are made. This was decided before seeing any of them. Condition 2 can therefore not be judged on 24 runs as planned.
