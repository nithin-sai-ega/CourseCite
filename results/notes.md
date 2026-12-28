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
