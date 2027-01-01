# The idea, and how the saved runs can contradict it

Written after the results of both experiments were known, and before the two counts below were made.

**Idea.** To follow a rule that the task doesn't mention, an agent has to do three things: notice that something may be missing, find it, and apply it. A rule file does the first two for the agent. So it should help most when a model applies rules well and doesn't notice that it lacks one.

**Count 1: clues.** For each task, rank the 25 documents by how well they match the task's own words (BM25, a standard search formula, k1 = 1.5, b = 0.75, words cut to their first five letters, common English words left out). A needed document in the first five has a clue in the task. The others don't.
- *Expected:* with the one sentence, Sonnet 4.6 and 5 find documents with a clue at least 20 points more often than those without. For Sonnet 5.6 the difference is below 10 points.
- *Wrong if* either fails. Then the trouble is reading at all, and not knowing what to look for.

**Count 2: new words.** In the searches of runs without help, count the words that are in neither the task nor anything the agent had read before that search.
- *Expected:* Sonnet 5.6 uses more such words in a run than any other model.
- *Wrong if* it doesn't.

---

# Added after counts 1 and 2, before counts 3 and 4

**Count 1 was wrong.** A clue in the task hardly helped the older models (2 points for Sonnet 4.6, 8 for Sonnet 5, 20 expected). Count 2 held: 5.1 new words in a run of Sonnet 5.6, 0.4 for Sonnet 5.5, less for the others. So the older models don't miss documents because they are hidden. They don't ask about rules that nobody mentioned.

**Changed idea.** The missing step is the question. An agent that asks about rules nobody mentioned needs no file. One that doesn't ask needs the answers given to it.

**Count 3: asking and effort.** If that is right, Sonnet 5.5 should ask more where it solved more.
- *Expected:* at `high` effort it uses at least twice as many new words in a run without help as at `medium`.
- *Wrong if* it uses fewer than that.

**Count 4: loud and silent rules.** Breaking some rules makes the code crash when it is called (an unregistered event or error code, a parameter that the wrapper has taken away). Breaking others gives code that runs and is wrong. An agent that tests its own code should catch the first kind and not the second, because it can't write a test for a rule it doesn't know.
- *Expected:* in runs without help where the agent tested its new function, at most 5% still have a loud mistake, and among the runs that didn't test it at least 25% do. Of the runs of Sonnet 4.6 that tested, fewer than 10% are solved. (I already knew that Sonnet 4.6 tested in 94% of these runs and solved 3%, so the last part is no real test.)
- *Wrong if* either share of loud mistakes is on the other side of its limit.

---

# Results

1. Wrong. Sonnet 4.6: 11% with a clue and 9% without. Sonnet 5: 42% and 33%.
2. Held. Sonnet 5.6 5.1 new words in a run, Sonnet 5.5 0.4, Sonnet 5 0.2, Sonnet 4.6 none.
3. Wrong. Sonnet 5.5 used 0.4 at medium and 0.6 at high, 1.4 times as many. It opened 1.8 and 5.4 documents, which I counted only after this.
4. Held. Loud mistakes were left in 0 of 158 runs that tested and in 38 of 106 (36%) that didn't. (First counted as 40. Two of them had a default value and didn't crash, and `explore.py` was corrected.) Sonnet 4.6 solved 3 of 58.

Found while checking, with no prediction: in all 73 failed runs that had tested the new function, the last test run had passed.

A review of the logs then showed that in the discount task the older models did notice the open question and closed it with a guess. So "they don't ask about rules that nobody mentioned" is not the whole story either. That led to `REPORTS.md`.
