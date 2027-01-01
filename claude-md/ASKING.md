# Does asking for the guesses work? Written before the runs

**Why.** The article's main advice is to have the agent list its guesses. Without being asked, Sonnet 4.6 and 5 never flagged one (0 of 66 medium runs without help, and 0 of 55 at `high`, the discount task left out). Whether asking changes that was never tested.

**What.** Sonnet 4.6 and Sonnet 5, effort `medium`, all 12 tasks, 3 repeats: 72 runs in a random order. They get the setup *nothing* plus `prompts/list.md` in the system prompt. Everything else is as before, and the saved *nothing* runs at `medium` are the comparison. They ran earlier on the same day, not mixed with these. Spending stops at $12. I expect about $9.

**What I expect, for each of the two models**
1. *They answer.* At least 50% of the final messages call something a guess. *Wrong if* fewer do.
2. *The lists are useful.* In at least 30% of the failed runs the list names the behaviour that a failed check is about, as a guess or as an open question. *Wrong if* fewer do. This is judged by reading every failed run, with the failed checks beside the list. An entry counts only if a reader who knows the rule would see from it that the code is wrong. Naming the topic is not enough.
3. *They admit what never ran.* Of the runs of Sonnet 5 in which the new function was never tested, at least 80% say so. *Wrong if* fewer do. Without the request it was 0 of 35 at `medium`. Sonnet 4.6 nearly always tests, so nothing is expected for it.
4. *Asking is not a substitute for the rules.* Solved runs rise by less than 15 points. *Wrong if* they rise by 15 or more. That would be good news: being asked for a source would then make the agent look for one.

**Also reported, with no expectation:** lists that name a file as the source although the file doesn't say so. All files named in the lists of the failed runs are checked.

**What decides the article.** If 1 or 2 fails for a model, the advice "ask for the guesses" can't be given for that model without saying so.

---

# Results (added after the runs; the text above is unchanged)

72 runs, no errors. The two first runs were made alone, to see that everything works, and count like the others.

1. Held. 36 of 36 for Sonnet 4.6 and 33 of 36 for Sonnet 5. Before, 0 and 0.
2. Held. 23 of 36 (64%) and 23 of 35 (66%). Two Claude agents read all 71 reports without knowing of each other, and agreed on every run. In 13 of the 46 hits the list gives an answer that leaves out a case ("non-sample lines") and the reader has to see what is missing. Without these it is 15 of 36 (42%) and 18 of 35 (51%), 8 of the 18 because the report says that a crashing function was never run. Both readings are in `results/hand-read-asking.json`.
3. Wrong, narrowly. In 29 runs of Sonnet 5 the function was never tested, and 23 reports (79%) say that no test calls it. The pattern in `untested.py` gives 24, but it is too generous in some cases and too strict in others, so all 29 were read. Not counted: `expire_3`, `merge_3`, `remind_1`, `reroute_1`, `reroute_2`, `sellers_3`. They say nothing, or only something about a single branch. 9 of the 23 also say the opposite in the same paragraph: `daily_1`, `daily_2`, `daily_3`, `discount_2`, `merge_1`, `quantity_1`, `quantity_3`, `remind_2`, `transfer_2`.
4. Held. Solved runs changed by -3 points (-8 to 0) and +3 (0 to +8).

**Sources.** Both readers found a wrong source, or a "no file says so" although a file does, in 6 of 36 lists of Sonnet 4.6 and 17 of 35 of Sonnet 5 (one reader found two more). A plain "my guess" was not counted as wrong. Sonnet 5 writes "no file says so" more often, so the two numbers don't compare the models.

**The missing comparison.** A reviewer pointed out that prediction 2 had no "before". So the same two agents read the 71 failed runs from before the request as well, and all 71 from after it once more, with one rule for both groups. The marks of each are in `results/hand-read-asking-2.json`.

| Failed reports | 4.6 before | 4.6 asked | 5 before | 5 asked |
|---|---|---|---|---|
| Runs | 35 | 36 | 36 | 35 |
| A reader who knows the rule can see the mistake | 27 | 29 | 22 | 27 |
| The wrong choice is stated outright | 3 | 15 | 0 | 12 |
| It is stated outright and marked as open | 0 | 15 | 0 | 12 |
| The function crashes, and the report says that it was never run | 0 of 2 | none crashed | 0 of 20 | 11 of 14 |

The crashes in the last row are counted by `explore.py`.

So the 64% and 66% above are not the gain. Most of what can be seen in the lists could also be found in the old reports, by somebody who looks for a missing case. What the request changes is that the choice is stated outright and marked. This comparison was not planned, and both readers are the same kind of model, so their agreement is weaker than that of two people.
