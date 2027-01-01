# When can you stop writing the file for the model?

Written before the first paid run of the main experiment.

## Question

Teams write files such as `CLAUDE.md` and `AGENTS.md` to tell a coding agent what is special about their project. Gloaguen et al. (arXiv 2602.11988) found no clear gain in solved tasks and more than 20% higher cost. The only Claude model they tested was Sonnet 4.5, and most of their tasks come from public repositories. Two things are left open, and this study is about them:

1. What happens when a task depends on rules that are written down in the repository's documents, and can't all be seen in the code?
2. Does the answer change from one generation of the same model to the next, and is one sentence ("read the docs first") as good as the whole file?

## What is compared

- **Models:** Claude Sonnet 4.6, 5, 5.5 and 5.6. Effort `medium` on all, adaptive thinking.
- **Setups:** *nothing*; *line*, one sentence that says to read `docs/` first; *file*, a summary of the project's rules in the system prompt. Every rule in the file is also in the repository.
- **Tasks:** 12 changes to one small Python project. Six were used in the second pilot, on Sonnet 4.6 and 5.6. Six are new, and no model has seen them. Both groups are reported apart.
- **Repeats:** 3. That is 4 × 3 × 12 × 3 = 432 runs, in rounds with a random order.
- **Effort check:** 48 more runs with *nothing*: Sonnet 4.6 at `high` and Sonnet 5.6 at `low`, each task twice.

## What is measured

- **Solved:** all hidden checks for the task pass, and so do the tests that came with the project.
- **Opened docs:** the agent opened at least one file in `docs/`.
- **Found:** the share of the documents a task needs that the agent opened or saw a line of in a search. The list is in `analyse.py`.
- **Cost:** from the token counts of every reply and Anthropic's prices of 31 December 2026, for each run and for each solved run.

Intervals come from drawing whole tasks again, because runs of the same task are alike.

## What I expect, and what would prove it wrong

1. **The need for the file goes away.** The file's gain in solved runs is at least 30 points larger on Sonnet 4.6 than on Sonnet 5.6. *Wrong if* the difference is below 30 points or its 95% interval includes 0.
2. **Newer models look for themselves.** With *nothing*, Sonnet 5.6 opens the docs in at least 80% of runs and Sonnet 4.6 in at most 40%. *Wrong if* either fails.
3. **One sentence is almost as good as the file on the old model.** On Sonnet 4.6, *line* solves at most 10 points less than *file*. *Wrong if* it is further behind.
4. **It is not only effort.** Sonnet 4.6 at `high` stays at least 30 points below Sonnet 5.6 at `medium`, both with *nothing*. *Wrong if* the gap is smaller.

These expectations come from the second pilot (6 of 6 against 1 of 6), so the new tasks matter most. If 1 holds on the old tasks and not on the new ones, I will say that it failed.

There is no expectation for Sonnet 5 and 5.5. No run has been made with them.

## Rules

- A run that ends with an API error, a refusal or too many calls counts as not solved, and is reported. A run cut short by the budget is not counted.
- No task, check or prompt changes after the first paid run. If a check turns out to be wrong, both results are reported, with and without it.
- At least 24 runs are read by hand: failures and successes, from every model, drawn at random.
- Spending stops at $83.

## What this can't show

One company's models, one small project written for this study, one language, 12 tasks. The generations differ in many ways, so this shows that something changed between them, not why.

## Checks made before the first run

- 138 answers with a known grade (13 right, 125 wrong or empty) were all graded correctly.
- A reviewer who had not seen the pilots looked for unfair checks. Two were found and fixed, and five gaps were closed. This changed the wording of four tasks and the checks of five.
