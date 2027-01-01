# Does Claude Sonnet still need a CLAUDE.md?

*Daniel Kang, December 2026*

In a small test project, an AI coding agent is asked to add a discount on a whole order. It splits the discount over the products, makes the cents add up, runs the tests and reports that it is done.

Some of the products are cookbooks. A contract with the publisher forbids selling them for less, so the agent has just written code that breaks a contract. The rule stands in one place, the notes of a phone call with the lawyer. They speak of a "reduction" and never of a "discount".

The usual fix is a file called `CLAUDE.md` or `AGENTS.md`. It lists what is special about a project and is given to the model every time. Somebody has to write it and keep it correct. I wanted to know whether newer models still need it.

So I gave this task and 11 others to four versions of Claude Sonnet, with and without such a file, and ran each one three times:

![Tasks solved by each model with no help, with one sentence, and with the whole file](figures/solved.svg)

- **The file helped three versions a lot and the newest one not at all.** Sonnet 5.5 solved 17% of its runs without it and 86% with it. Sonnet 5.6 solved all 36 without it, because it searched the documents by itself.
- **A setting explains part of the gap.** Claude models have an effort setting. Higher means more work and more cost for each task. The chart shows medium effort. At high, which is its default, Sonnet 5.5 solved 64% without the file.
- **For the three older versions, telling the model to read the documentation helped much less than the file.** Sonnet 4.6, the oldest, then opened documents in every run, but found only 11% of those it needed.

## What was tested

The project is an order and stock system in Python, made for this study, with about 500 lines of code and 25 short documents. Some of its rules can be seen in the code. Others are only in the documents, spread over notes from finance, sales, the warehouse and a lawyer.

Each task adds one feature, such as returns or moving stock. Most only hint at the rules. The one about unpaid orders says that "orders that we shouldn't void this way stay as they are", and not which ones.

There were three setups:

- **No help.** The model gets the task, and tools to list, search, read and edit files and to run the tests. The README mentions the `docs/` folder.
- **One sentence.** The same, plus: "Before you change anything, read the documentation in `docs/` that has to do with your task."
- **The whole file.** No help, plus about 400 words that sum up the project's rules. Everything in them is also in the repository.

The models ran in a small agent program of my own and not in Claude Code. The sentence and the file were part of the system prompt.

A run counts as solved if hidden checks for the task pass and the project's own tests still do. There were 432 runs. Before the first one I wrote down [four predictions](PREREGISTRATION.md), based on a small pilot, and what would prove each of them wrong. Three held.

Two things help to read the numbers. I had made the tasks harder after a first pilot, and Sonnet 4.6 then failed most of them, so low scores for older models are partly by design. And I built the project, the tasks and the checks with Claude Opus 5.6, a model of the same generation as Sonnet 5.6. Its documents may be written in a way that suits its relatives.

## The file helped three versions and not the fourth

| | No help | One sentence | Whole file | What the file adds, in points |
|---|---|---|---|---|
| Sonnet 4.6 | 3% | 14% | 53% | 50 (28 to 75) |
| Sonnet 5 | 0% | 6% | 44% | 44 (19 to 69) |
| Sonnet 5.5 | 17% | 39% | 86% | 69 (44 to 92) |
| Sonnet 5.6 | 100% | 97% | 100% | 0 |

*Medium effort, 36 runs in each cell. The ranges are 95% intervals from drawing whole tasks again, because three runs of one task are alike. There is none for Sonnet 5.6. It solved everything without the file, so these tasks can't show any gain.*

I had predicted that the file would help the oldest model at least 30 points more than the newest. It was 50. The result doesn't hang on the six tasks I had already used in a pilot. On those the difference was 44 points (11 to 78), and on six new ones 56 (22 to 89).

Without the file, Sonnet 5.5 found 42% of the documents it needed and Sonnet 5.6 found 99%. In the discount task, Sonnet 5.6 came across the lawyer's rule the same way in all five runs without help. It searched all files for other words for a discount. One of its searches was for `reduc|off the|money off|rebate|voucher|sample|whole order`. In 132 runs it failed once, and that was a discount run in which it never saw the note.

It opened documents in 94% of its runs even when it had the file. The file also saved no money there: $0.095 a run with it and $0.096 without.

## Older models opened documents, but not the right ones

My wrong prediction was about the single sentence. I expected it to come within 10 points of the whole file on Sonnet 4.6. It was 39 points behind.

Sonnet 4.6 did what the sentence says. It opened a document in 14% of its runs without it and in all of them with it. In 32 of 36 runs it opened the glossary or the notes about the code. Ten runs read nothing beyond such general pages. The others added one to three more, often the wrong ones:

![After the sentence, Sonnet 4.6 found 11% of the documents it needed, Sonnet 5 30%, Sonnet 5.5 73% and Sonnet 5.6 99%](figures/docs.svg)

Nothing in the glossary says that a lawyer's note matters for a discount. (The notes about the code are not counted as a needed document, although every task depends on them. With them, Sonnet 4.6 found 18%.)

## How much of it is the effort setting?

Medium effort is the default only for Sonnet 5.6. The other three default to high, so I ran them again at high, without help:

| | Effort | Solved | Needed documents found | Cost of a run |
|---|---|---|---|---|
| Sonnet 4.6 | medium | 3% | 2% | $0.165 |
| | high | 8% | 2% | $0.252 |
| Sonnet 5 | medium | 0% | 10% | $0.059 |
| | high | 8% | 36% | $0.127 |
| Sonnet 5.5 | medium | 17% | 42% | $0.043 |
| | high | **64%** | 73% | $0.076 |
| Sonnet 5.6 | low | 100% | 98% | $0.085 |
| | medium | 100% | 99% | $0.096 |

*36 runs in each row, except 24 for Sonnet 4.6 at high and Sonnet 5.6 at low. I added the high runs of Sonnet 5 and 5.5 after seeing the main results, with [a prediction of their own](FOLLOWUP.md).*

High effort hardly changed how many tasks the two oldest models solved. For Sonnet 5.5 it changed a lot. It found more documents. It also wrote and ran tests for its new code in 28 of 36 runs, and at medium effort in none. When it found all the documents it needed, it solved the task in 14 of 15 runs. Otherwise it did so in 9 of 21.

My prediction was that Sonnet 5.5 would stay at 70% or less, and whether that held depends on one debatable check. It expects unpaid orders from an old system to be cancelled like all others. The documents don't say so, and leaving them alone is a reasonable choice. If I accept it, Sonnet 5.5 solved 72%, and my prediction was wrong. Sonnet 5.6 did better either way. But the step between the two is partly a step in the setting. (In the main experiment, accepting those answers moves no result by more than 6 points and changes no verdict.)

## Many failures were crashes

Many failed runs crash the first time anyone calls the new function, because it wasn't connected correctly to the rest of the program. The code alone shows how to do that.

I hadn't planned for this. I repaired these mistakes with a script and graded the runs again. Sonnet 5 and 5.5 needed it in 65 of 216 runs at medium effort, and 13 of those then passed. After the repairs the file's gain was 50 points for Sonnet 5 and 61 for Sonnet 5.5, so most of it is not about crashes.

These two models rarely tried what they had written. At medium effort they wrote and ran a test for the new function in 6 of 216 runs. Sonnet 4.6 did in 91 of 108, and Sonnet 5.6 in all 108. Sonnet 5.5 usually admitted it: "I didn't write tests for the new function, so it hasn't been run." Sonnet 5 reported that the tests pass. They did, but almost none of them called the new function.

## What others have found

**Vercel published the same trend first.** It [tests models on Next.js tasks](https://nextjs.org/evals/agents-md) with and without a short `AGENTS.md` that points to the documentation. I counted the tasks that were run both ways in its [data](https://github.com/vercel/next-evals-oss). With the pointer, Sonnet 4.6 went from 12 of 21 to 21 of 21 and Sonnet 5 from 23 to 28 of 28. Opus 5.5 solved all 28 either way. A task counts as solved there if one of four attempts works, and the settings changed over the year, so the numbers can't be compared with mine.

There, a pointer was enough for Sonnet 4.6, and here it wasn't. My guess is that it matters how easily the right page can be recognized. A task about caching leads to the page about caching. A task about discounts doesn't lead to a call with a lawyer. I haven't tested this.

**A study of contribution rules fits my result better.** In [RepoComplianceBench](https://arxiv.org/abs/2607.26819), a sentence saying that a project has a policy on AI contributions didn't change how often Sonnet 4.6 disclosed that AI had been used. It was 37% with and without it. With the rule itself in the file, it was 77%.

**Two studies found no clear gain from such files.** [Gloaguen and colleagues](https://arxiv.org/abs/2602.11988) measured 2.4 points for files written by developers, which was not significant, and a cost up to a fifth higher. Their newest Claude model was Sonnet 4.5. A [smaller study](https://arxiv.org/abs/2607.27250) with Sonnet 4.6 and GPT-5.5 found no measurable difference either. I think the tasks explain it. Theirs came from real pull requests, where the code and the issue often say enough. Most of mine depend on a rule that the task doesn't mention and that often stands only in the documents.

## What I would do

**Don't delete the file yet.** I tested a file that repeats what the documents say. If a rule is only in your `CLAUDE.md`, this result says nothing about it. Move it into the documents first. Then compare.

**Compare on your own tasks.** Pick some that depend on your rules, run them several times with and without the file, and do it again when you change the model or its effort. With 12 tasks my intervals were still about 25 points wide on each side, so a handful of tasks will only show a large effect.

**With an older or cheaper setup, write the rules down in the file.** Sonnet 5.5 at medium effort solved 86% with the file for $0.043 a run. At high effort without it, it solved 64% for $0.076. Sonnet 5.6 at low effort solved all of its 24 runs without the file, for a little more, $0.085.

**With a model that searches, take care of the documents.** It can only find what somebody has written down. Outdated documents may become a bigger risk, but I didn't test that.

**Have the agent call its new code before it reports success.**

Anthropic's engineers [say something similar](https://www.anthropic.com/engineering/harness-design-long-running-apps) about everything that is built around a model. Each part "encodes an assumption about what the model can't do on its own", and such assumptions go out of date.

## What this doesn't show

- **Large projects.** An agent can search 25 short documents quickly. With 2,500 it may miss more and cost more.
- **Everyday work.** I chose tasks that depend on hidden rules. Many real ones don't.
- **Claude Code, other agents or other companies' models.** All runs used my own small program and Claude Sonnet.
- **That Sonnet 5.6 never fails.** A model that fails now and then can also solve 36 of 36.
- **What the file adds at high effort.** I only ran that without the file.
- **The best possible file.** Mine left out one detail about gift cards, which cost Sonnet 4.6 and 5 five runs. And all five failures of Sonnet 5.5 with the file were one rare case, old orders with a return on them.

## Check it yourself

The plans, tasks, prompts, checks and the full log of every run are in this folder. [DATA.md](DATA.md) says which script prints which number, and none of them costs anything. To check the grading, 36 runs were drawn at random, with failures and successes from every model. Claude Opus 5.6 read their code, failed checks and final messages one by one. It found 35 grades right, and the other one is the debatable check.
