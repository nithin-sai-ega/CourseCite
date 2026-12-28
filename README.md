# CourseCite

CourseCite answers questions about Rutgers New Brunswick computer science courses and degree rules, and links the page behind each answer. If the pages don't have the answer, it says so.

This is an unofficial student project, not connected to Rutgers. It can be wrong, so check anything important with a CS advisor.

![CourseCite answering a question about machine learning courses, with links to four course pages](docs/screenshot.png)

## How it works

```
question -> search -> enough evidence?
                        yes -> answer with sources -> check the source numbers -> show
                        no, first time -> reword the question -> search again
                        no, second time -> "I couldn't find that"
```

1. **Download:** 56 public pages are saved once, one at a time, with a pause between them.
2. **Split:** each page is cut into chunks by heading, 174 in total. Every chunk starts with its page title, so it makes sense alone.
3. **Search:** the question and the chunks are turned into embeddings, and the 15 closest chunks are used.
4. **Answer:** the model may only use those chunks and must give a source number after each fact.
5. **Check:** code rejects an answer with missing or made-up source numbers.

| Tool | Why |
|---|---|
| `bge-small-en-v1.5` embeddings | Free, runs on a laptop, and reads up to 512 tokens |
| Chroma | Saves the index to disk. With 174 chunks, NumPy would also work |
| BM25 (`rank-bm25`) | Used only in the experiment below, to test keyword search |
| LangGraph | Makes the branches and the single retry easy to see and test. Plain `if` statements would also work |
| Claude Haiku 5.5 | Low cost: about 0.06 cents per question |
| Streamlit | A simple web page in one file |

## Results

The 30 test questions were written before the search was built. 10 were for practice and 20 were kept for one final test. Nothing was tuned after the final test.

| Version | Facts correct | Link supports the answer | Refused correctly | Input tokens per question |
|---|---|---|---|---|
| **A: meaning search (the app)** | 16 of 17 | 17 of 17 | 3 of 3 | 5,106 |
| B: meaning + keyword search | 16 of 17 | 16 of 17 | 2 of 3 | 5,000 |
| C: every page in the prompt, no search | 16 of 17 | 17 of 17 | 3 of 3 | 34,723 |

| Search only | Hit@5, practice | MRR, practice | Hit@5, final | MRR, final |
|---|---|---|---|---|
| A | 9 of 9 | 0.889 | 16 of 17 | 0.912 |
| B | 9 of 9 | 0.806 | 16 of 17 | 0.941 |

Hit@5 is how often a correct page was in the top 5 results. MRR also rewards ranking it higher.

Keyword search made no clear difference: it ranked slightly worse on the practice questions and slightly better on the final ones. The app uses the simpler version. With this few questions, small differences mean little.

Every answer and mark is in [results/](results), with longer notes in [notes.md](results/notes.md).

## What failed

- **"What are the prerequisites for CS437?"** All three versions said none are listed. The CS437 page does leave them blank, but the CS214 and CS336 pages say they are prerequisites for it. The model was given those pages and did not connect them.
- **A real link that doesn't support the claim.** In one answer, version B gave correct prerequisites but linked a page that doesn't state them. The code checks that a source exists, not that it says what the answer claims.
- **Incomplete answers in practice.** "Which courses cover machine learning?" missed two courses when the model got only 5 chunks. That is why it now gets 15.

## Limits

- One department, and pages saved on one date. Some pages are out of date: many still name CS111 and CS112, which are being replaced.
- 30 questions, checked by one person who had already read the pages.
- Page text is marked as information, not instructions, in the prompt. That lowers the risk of a page containing hidden instructions but does not remove it.
- It has no live data, so it can't answer questions about open seats or class times.

## Would I use search here again?

Not for accuracy. Putting every page in the prompt did just as well at this size. Search used about one seventh of the input, and it would matter much more with thousands of pages, which would not fit in one prompt.

## Setup

You need Python 3.13 and an Anthropic API key. The page text is not in this repo because it isn't mine to republish, so the first step downloads your own copy. It takes about two minutes.

```
git clone https://github.com/nithin-sai-ega/CourseCite.git
cd CourseCite
python -m venv .venv
.venv\Scripts\activate            # Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt

python -m coursecite.download     # save the pages
python -m coursecite.chunk        # split them
python -m coursecite.search       # build the search index
```

Create a file named `.env` in the project folder with your key. Git ignores it.

```
ANTHROPIC_API_KEY=your-key-here
```

Then open the page, or ask from the command line:

```
streamlit run app.py
python -m coursecite.answer "What do I need before CS344?"
```

## Tests

```
python -m pytest
```

The tests use made-up course pages and a fake answer model, so they need no API key and no Rutgers text. They also run the real search on six made-up courses and fail if its scores drop. GitHub runs them on every push. They do not check the real model's answers. Those were run once and marked by hand, as described above.

To score the search again on the practice questions, run `python -m coursecite.evaluate`.
