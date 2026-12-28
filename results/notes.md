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
