# Notes on the data

**Cost.** Main experiment $50.67, follow-up $7.31, pilots about $6.30, from the token counts and Anthropic's prices of 31 December 2026. All runs were made on that day.

**Models.** `claude-sonnet-4-6`, `claude-sonnet-5`, `claude-sonnet-5-5`, `claude-sonnet-5-6`, with adaptive thinking. Every reply names the model that wrote it, and it was always the one that was asked for.

| To see | Run |
|---|---|
| Solved runs, intervals, costs, documents opened and found | `python analyse.py` (planned before the main experiment) |
| The `high` runs of Sonnet 5 and 5.5 | `python followup.py` (planned after the main results, before its own runs) |
| Results with and without the debatable check | `python debatable.py` (made afterwards) |
| Wiring mistakes, and which agents tried their own code | `python explore.py` (made afterwards, takes a minute or two) |
| Which documents were read, how Sonnet 5.6 found the lawyer's rule, the shares with `decisions.md`, tests at high effort | `python mechanism.py` (made afterwards) |
| The figures | `python figures.py` |

Before that, run `pip install anthropic` (the scripts import it, but reading the results needs no key) and unpack the runs: `python -m tarfile -e results/main.tar.xz results`, and the same for `followup.tar.xz`.

**Plans.** `PREREGISTRATION.md` and `FOLLOWUP.md` were written before the runs they describe. The `.sha256` files next to them hold the hashes of the plan, tasks, checks, prompts and programs at that time. Nobody outside can confirm the date, so you have to take my word for it. `run.py` no longer matches its hash, because the function that reads the API key was replaced for this public copy. Nothing else in it changed.

`PILOT.md` and `PILOT2.md` mention the folders `v1/` and `v2/`. They held earlier versions of the tasks and are not included here.

**"Needed documents".** The list for each task is in `analyse.py` and was written before the main experiment. A document counts as found if the agent opened it or saw a line of it in a search. The list leaves out `decisions.md`, which every task needs, and for `reduce` it should also have had `operations/old-system.md`. Adding `old-system.md` changes the shares by 2 points at most. Adding both raises the shares after the one sentence from 11%, 30%, 73% and 99% to 18%, 42%, 81% and 99%.

**How the study was made.** The project, tasks, checks, programs and a first draft of the article were written with Claude Opus 5.6, which also read the sampled runs. Two more Claude agents that had not seen the work reviewed the article against the data.

**Read by hand.** `results/hand-read.json` (28 runs) and `results/hand-read-followup.json` (8 runs), drawn with a fixed seed: a set number of failures and successes for each model, as far as there were enough.

**Run it again.** `python run.py go` costs about $51 and needs the variable `ANTHROPIC_API_KEY`. It runs code that a model wrote. `sandbox.py` keeps that code away from files, programs and the network, but it is a guard against accidents and not against an attacker.
