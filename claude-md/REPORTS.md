# Guesses that aren't reported: what I expect, written before counting

**Where this comes from.** A reviewer read the runs of the discount task and showed that the older models did notice the open question ("the lines that can have one"), answered it with a guess, tested the guess and reported it as a fact. I then read all 23 discount runs without help. So that task can't test the idea any more, and it is left out below. The other 11 tasks are counted, 241 runs without help at every effort level. I have read some of these final messages before, while checking grades, but never counted this.

**Two marks on the final message of a run, set by the patterns in `reports.py`:**
- *Flag:* it tells the reader that something was open, assumed or should be checked.
- *Source:* it names the documents as the place a rule came from.

**Expected**
1. Sonnet 4.6 and 5 flag something in fewer than 15% of runs each, Sonnet 5.6 in more than 60%.
2. Of the failed runs of Sonnet 4.6 and 5, fewer than 15% carry a flag.
3. Within Sonnet 5.5, runs that name a source are solved at least 20 points more often than runs that don't.

**Wrong if** a share falls on the other side of its limit. Patterns can misread a sentence, so 20 messages drawn at random are read afterwards, and the result is reported with the number of wrong marks.

---

# Results (added after the count; the text above is unchanged)

"A reviewer" above was a Claude agent, asked to review the article critically.

The numbers of runs above were wrong: 22 discount runs had been read, and 242 others were counted.

1. Held. Sonnet 4.6 flagged 0 of 55, Sonnet 5 0 of 66, Sonnet 5.6 36 of 55 (65%). Sonnet 5.5: 38 of 66 (58%).
2. Held. 0 of the 115 failed runs of Sonnet 4.6 and 5.
3. Held as written, 46% and 24%, and it is weak. At `high` alone it is 62% with a source and 67% without.

**Check of the patterns.** Of 20 messages drawn at random, 2 marks for a flag were wrong, both missed flags (number 5, Sonnet 5.6, and number 15, Sonnet 5.5). A reviewer who read more of them found both kinds of error for Sonnet 5.6, about 7 flags that only name a rule and about 8 real flags that were missed. So 58% and 65% mean "about 60%", and the order of the two models means nothing. Because 0 is a strong claim, all 121 messages of Sonnet 4.6 and 5 were also searched with a wider pattern ("you", "decid", "choice", "unless" and others). It gave four sentences, and none of them is a flag. In the discount task, which is not counted, one of the 11 runs of Sonnet 4.6 and 5 matched the pattern, by mistake: "to confirm nothing broke".

**Found afterwards, by reading, with no prediction.** In the 23 failed runs of Sonnet 5.5 with a flag, the flag is about the failed behaviour itself in 7: `expire_2_medium`, `expire_1_high` (both the debatable check), `returns_1_medium` (two of three failures), `returns_2_medium` (one of two), `returns_2_high`, `writeoff_1_medium` and `reroute_2_high`. Flags are as common in its solved runs (15 of 25) as in its failed ones (23 of 41). In the 6 runs of `daily` it asks how to count an order with nothing but samples, and the failed check is about an order with nothing but gift cards.

In `expire`, `remind` and `reduce`, the reasoning of Sonnet 4.6 takes up the open phrase of the task and fills it in 13 of 15 runs without help. Not in `remind_1_high`, and it is unclear in `reduce_2_high`. None of the 15 reports has a flag, and 14 runs failed.

Whether a report says that the new function was never tested is counted by `untested.py`: 0 of 60 for Sonnet 5, 44 of 44 for Sonnet 5.5.
