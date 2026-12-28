# Search experiment: does keyword search help?

Practice questions only (9 with a correct page, 1 that should be refused).

| Search | Hit@5 | MRR |
|---|---|---|
| A: meaning search | 9 of 9 | 0.889 |
| B: meaning + keyword search | 9 of 9 | 0.806 |

- B did not help here. Two questions got worse (q02 from 1st to 2nd, q09 from 2nd to 4th) and none got better.
- Why: keyword search also finds pages that only mention a course number or the word "electives".
- What B is good at: bare course numbers. For "can I take 336 after 205", A missed CS336 and B put it first. No practice question is worded like that.
- Hit@5 was already perfect with A, so these questions could only show a change in order. Nine questions are too few to prove a small difference.

The app uses A for now. Both are compared again on the 20 final questions.

# Answer check: how many chunks should the model get?

The first real run on the practice questions gave two correct but incomplete answers. Search caused both.

- "CS111 is gone. What do I take now?" found the right page but not the section on choosing between CS120 and CS121. That section is now added whenever a result mentions CS111 or CS112.
- "Which courses cover machine learning?" missed CS440 (11th in the results) and CS439 (13th), because the model only got 5 chunks.

After adding the section, each practice question was asked twice with 5, 10 and 15 chunks. The answers were read by hand.

| Chunks | Complete answers, run 1 | Run 2 | Machine learning question |
|---|---|---|---|
| 5 | 8 of 9 | 8 of 9 | 2 of 4 courses |
| 10 | 8 of 9 | 8 of 9 | 2 of 4 courses |
| 15 | 8 of 9 | 9 of 9 | 4 of 4 courses |

- The app now uses 15. The open seats question was refused every time.
- With 15, one of the two CS111 answers left out the placement test, so more text can also make the model skip a detail.
- 15 was chosen with these same questions, so this is not proof that it is better in general.
- Hit@5 was 9 of 9 the whole time. It checks for the right page, not the right section.

# Final test: 20 unseen questions

Run once. Nothing was tuned after seeing these results. 17 questions have an answer and 3 should be refused. Every answer was checked against the saved pages. The marks are in `final_marks.csv`.

| Version | Facts correct | Link supports the answer | Refused correctly | Input tokens per question | Cost for all 20 |
|---|---|---|---|---|---|
| A: meaning search (the app) | 16 of 17 | 17 of 17 | 3 of 3 | 5,106 | 1.2 cents |
| B: meaning + keyword search | 16 of 17 | 16 of 17 | 2 of 3 | 5,000 | 1.2 cents |
| C: every page, no search | 16 of 17 | 17 of 17 | 3 of 3 | 34,723 | 7.1 cents |

| Search | Hit@5 | MRR |
|---|---|---|
| A | 16 of 17 | 0.912 |
| B | 16 of 17 | 0.941 |

**What failed**

- q08, prerequisites for CS437, failed in all three versions. The CS437 page leaves its prerequisites blank, but the CS214 and CS336 pages say they are prerequisites for it. All three versions had those pages, so this was the model, not the search.
- q22 has a smaller form of the same problem. The answer is right, but it adds that CS460 lists no prerequisites, and the CS206 page mentions CS460.
- q21 with B gave true prerequisites for CS437 but linked a page that does not state them. The code only checks that a source exists, so it did not catch this.
- q30 with B said it could not answer, then gave related facts instead of the refusal message.

**What this shows**

- Keyword search made no clear difference. B ranked worse on the practice questions and slightly better here, because of one question (q08).
- Both searches missed the electives page in the top 5 for q14. The app still answered correctly, because the model gets 15 chunks and the page was 7th.
- Search was not needed for accuracy at this size. C was as good as A, but used about 7 times the input tokens. Search would matter more with more pages.
- One question is worth 5 points out of 100 here, so small differences mean little.
- The person who set the questions had read these pages, and the final questions were seen while the app was being built, although they were never scored or tuned on.
