# Notes on the data

**Cost.** Main experiment $50.67, follow-up $7.31, the request for guesses $9.75, pilots about $6.30, from the token counts and Anthropic's prices of 31 December 2026. All runs were made on that day.

**Models.** `claude-sonnet-4-6`, `claude-sonnet-5`, `claude-sonnet-5-5`, `claude-sonnet-5-6`, with adaptive thinking. Every reply names the model that wrote it, and it was always the one that was asked for.

| To see | Run |
|---|---|
| Solved runs, intervals, costs, documents opened and found | `python analyse.py` (planned before the main experiment) |
| The `high` runs of Sonnet 5 and 5.5 | `python followup.py` (planned after the main results, before its own runs) |
| Results with and without the debatable check | `python debatable.py` (made afterwards) |
| Wiring mistakes, and which agents tried their own code | `python explore.py` (made afterwards, takes a minute or two) |
| Which documents were read, how Sonnet 5.6 found the lawyer's rule, the shares with `decisions.md`, tests at high effort | `python mechanism.py` (made afterwards) |
| What the final messages flag, and which sources they name | `python reports.py` (planned in `REPORTS.md` after the discount runs had been read), `python reports.py sample` prints the 20 messages that were read |
| Whether a report says that the new code was never tested | `python untested.py` (made afterwards) |
| New words in searches, loud mistakes, the agent's own tests | `python clues.py` (planned in `IDEA.md` after both experiments) |
| The cookbook rule as a test and as a check in the code | `python guard.py` (made afterwards) |
| What changes when the models are asked for their guesses | `python asking.py` (planned in `ASKING.md` before its runs), `python asking.py failed` prints the reports of the failed runs |
| The figures | `python figures.py` |

Before that, run `pip install anthropic` (the scripts import it, but reading the results needs no key) and unpack the runs: `python -m tarfile -e results/main.tar.xz results`, and the same for `followup.tar.xz` and `asking.tar.xz`.

**Plans.** `PREREGISTRATION.md`, `FOLLOWUP.md` and `ASKING.md` were written before the runs they describe. The `.sha256` files next to them hold the hashes of the plan, tasks, checks, prompts and programs at that time. For `ASKING.md`, only the plan and the new prompt were hashed. Nobody outside can confirm the date, so you have to take my word for it. `run.py` no longer matches its hash, because the function that reads the API key was replaced for this public copy. Nothing else in it changed.

`PILOT.md` and `PILOT2.md` mention the folders `v1/` and `v2/`. They held earlier versions of the tasks and are not included here.

**"Needed documents".** The list for each task is in `analyse.py` and was written before the main experiment. A document counts as found if the agent opened it or saw a line of it in a search. The list leaves out `decisions.md`, which every task needs, and for `reduce` it should also have had `operations/old-system.md`. Adding `old-system.md` changes the shares by 2 points at most. Adding both raises the shares after the one sentence from 11%, 30%, 73% and 99% to 18%, 42%, 81% and 99%.

**How the study was made.** The project, tasks, checks, programs and a first draft of the article were written with Claude Opus 5.6, which also read the sampled runs. Three more Claude agents that had not seen the work reviewed versions of the article against the data. The idea of the unreported guess came out of the last of these reviews.

**Read by hand.** `results/hand-read.json` (28 runs) and `results/hand-read-followup.json` (8 runs), drawn with a fixed seed: a set number of failures and successes for each model, as far as there were enough. `results/hand-read-asking.json` has the two separate readings of all 71 failed runs from the request for guesses, each by a Claude agent. `results/hand-read-asking-2.json` has their second round, which also covers the 71 failed runs from before the request.

**Run it again.** `python run.py go` costs about $51 and needs the variable `ANTHROPIC_API_KEY`. It runs code that a model wrote. `sandbox.py` keeps that code away from files, programs and the network, but it is a guard against accidents and not against an attacker.

**All predictions.**

| Written in | Prediction | Result |
|---|---|---|
| `PREREGISTRATION.md` | 1. The file helps Sonnet 4.6 at least 30 points more than Sonnet 5.6 | held, 50 |
| | 2. Without help, Sonnet 5.6 opens documents in at least 80% of runs and Sonnet 4.6 in at most 40% | held, 100% and 14% |
| | 3. On Sonnet 4.6 the sentence is at most 10 points behind the file | wrong, 39 |
| | 4. Sonnet 4.6 at `high` stays at least 30 points below Sonnet 5.6 | held, 8% and 100% |
| `FOLLOWUP.md` | Sonnet 5 and 5.5 at `high` solve at most 70% without help | 8% and 64%, so it held. If the debatable check is accepted both ways, 5.5 has 72% and it is wrong |
| `IDEA.md` | four, two for each of two versions of the idea | 2 and 4 held, 1 and 3 were wrong |
| `REPORTS.md` | three about flags and sources | all held, the third only weakly |
| `ASKING.md` | 1. When asked, at least 50% of reports call something a guess | held, 100% and 92% |
| | 2. At least 30% of the reports of failed runs point to the mistake | held, 64% and 66%, but see the comparison at the end of `ASKING.md` |
| | 3. Sonnet 5 says so in at least 80% of runs in which it never tested | wrong, 79% |
| | 4. Solved runs rise by less than 15 points | held, -3 and +3 |
