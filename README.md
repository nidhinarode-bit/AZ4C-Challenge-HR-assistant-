# AZ4C Campus Assignment, Level 4: HR policy assistant

Welcome. This is the level 4 problem in AZ4C's campus drive. It should take **about 15 to 20 hours**, and you have
**4 days** to submit it. You only need free tools: Python 3.10 or newer, Git and a GitHub account. A free local
model (Ollama) is optional.

Level 4 is hard on purpose. **An unfinished solution with clear reasoning can score more than a finished level 1.**
If you run out of time, stop, and write down what works, what doesn't, and what you would do next.

> **Keep the `assistant` folder and its function names as they are.** Our hidden tests run your code through
> them, so a renamed or moved folder can't be graded. Add your own files and modules around them. We grade
> one problem: if you started another level first, delete that level's folder before you hand in.

## The business problem

Tarangini Softworks (a made-up company) has 1,200 employees and a long employee handbook: 25 chapters, over 100
numbered sections, tables and appendices. Every day HR answers
the same questions: "How many leaves do I have?", "Can I work from home on Friday?", "What is the hotel limit in
Pune?". The answers are all in the handbook, but nobody reads it.

HR wants an assistant that:

1. answers **only from the handbook**, never from general knowledge;
2. says **which section** the answer comes from (for example "4.2 Earned leave"), so people can check it;
3. replies **"Please ask HR"** when the handbook doesn't cover the question, instead of guessing.

A wrong answer here is worse than no answer: an employee who is told the wrong notice period can lose money.

## Get started

```bash
python data/generate.py --me your.email@example.com   # use the email your invitation was sent to
pip install -r requirements.txt
python -m pytest            # the sample tests: they fail until you write your code
```

`generate.py` makes **your own** `data/handbook.md` and `data/sample_qa.json`. Every student's handbook has
different numbers, so please use the email your invitation was sent to.

Read the handbook before you write code. Look for the tricky parts: an old policy replaced by a new one, exceptions,
tables, sections that look alike, worked examples.

## Step 1: research first (RESEARCH.md)

Before you build, find out how this is usually done, and fill in `RESEARCH.md` (one page). Compare at least:

- **Chunking:** how to split a long document (by heading, by fixed size, with overlap...). What goes wrong with each?
- **Retrieval:** keyword search (for example BM25), vector search (embeddings), and hybrid (both). Which fits a
  handbook full of numbers and section names?
- **Stopping made-up answers:** how does your assistant know when the handbook doesn't answer the question?
- **Your test set:** write **at least 20 questions** with the right answer and section (include some the handbook
  does not cover, and some phrased differently from the handbook). Report your own accuracy on them.

## Step 2: build the assistant

Write `answer(question)` in `assistant/qa.py`. Its docstring is the contract:

```python
answer("How many earned leaves do I get?")
# {"answer": "You get 18 days of earned leave a year.", "section": "4.2 Earned leave"}

answer("Does the company pay for my gym?")
# {"answer": "The handbook does not cover this. Please ask HR.", "section": None}
```

You choose the method. Some options:

- **No model:** keyword retrieval plus rules to pull out the right sentence. Free, fast, and you can explain every
  answer.
- **With a model:** retrieve the right sections, then ask a model to answer from them only. `assistant/llm.py` calls
  any OpenAI-compatible endpoint (Ollama on your laptop is free; Azure for Students also works). Read its docstring.

You may use any library (list it in `requirements.txt`). Two rules:

- Always read the handbook with `load_handbook()`: we test on a handbook you have not seen (same sections, different
  numbers), so answers typed into your code will be wrong.
- We test with **our own model settings** (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`), so don't hard-code yours, and
  never commit an API key.

## Deliverables

1. A **public GitHub repository** with your code, your own tests in `tests/`, and this README with your notes below.
2. `RESEARCH.md`, filled in.
3. A **video of at most 5 minutes** (screen and voice): run your assistant on a few questions, including one it
   should refuse, and explain one design choice in your own words. Upload it unlisted to YouTube, Loom or Google
   Drive.

## How we score (100 points, plus a level 4 bonus of 15)

| Part | Points |
| --- | --- |
| Hidden tests: 30 questions on a handbook you haven't seen (right fact, right section, "ask HR" when it isn't there) | 50 |
| RESEARCH.md: what you compared, what you chose and why, your accuracy on your own test set | 15 |
| Video | 15 |
| Code quality | 10 |
| Your own tests | 5 |
| README notes and an honest AI-use note | 5 |

In the hidden tests, **a made-up answer to a question the handbook doesn't cover costs you points**; "Please ask HR"
does not. Some questions are phrased differently from the handbook, some have two parts, and some try to trick the
assistant.

## Rules

- Your own work. AI tools (ChatGPT, Copilot, others) are allowed: say how you used them in your notes. Be honest: it
  counts, and you must be able to explain your code in the video.
- Don't edit the generated data files. Don't commit API keys.

## Submit

Push your work to a public GitHub repository, then use the submit link in your invitation email to send us the
repository link and the video link before the deadline.

## Your notes

### How to run it

Python 3.10 or newer. The assistant itself uses only the standard library; `pytest` is for the tests.

```bash
python data/generate.py --me <your email>
pip install -r requirements.txt
python -m pytest                                   # sample tests + my own tests (31)
python demo.py                                     # five example questions, one at a time
python demo.py "How long is probation?"            # any question
python -m evaluation.evaluate --show               # my test set on 6 generated handbooks
python -m evaluation.evaluate --holdout            # the questions I never tuned on
python -m evaluation.compare                       # the comparison table in RESEARCH.md
```

A model is optional. If `LLM_BASE_URL` / `LLM_MODEL` / `LLM_API_KEY` point to an OpenAI-compatible endpoint (Ollama by
default), borderline questions get a second check from it. Without a model those questions get "Please ask HR".
Set `HR_ASSISTANT_NO_LLM=1` to switch the model off.

### How it works

```
question ─► split into parts ─► for each part:
              words + HR synonyms ─► BM25 over handbook sections (Appendix A left out)
              ─► coverage of the best section ≥ 0.6 ─► quote its best sentence(s)
              ─► 0.35–0.6 ─► model judges the section; keep only sentences really in it
              ─► otherwise ─► "Please ask HR"
```

| File | Job |
| --- | --- |
| `assistant/handbook.py` | Splits the Markdown into numbered sections; tables become sentences |
| `assistant/text.py` | Tokens, a tiny stemmer, stopwords, HR synonyms |
| `assistant/bm25.py` | BM25 ranking, written out in full |
| `assistant/retrieval.py` | Finds the best section and its coverage of the question |
| `assistant/extract.py` | Picks the sentence(s) to quote |
| `assistant/questions.py` | Splits two-part questions |
| `assistant/verify.py` | The model's second opinion, checked against the handbook |
| `assistant/qa.py` | `answer()`: puts it together |
| `evaluation/` | My test set, the scorer, and the comparison behind RESEARCH.md |

### What was hard

- **Knowing when to refuse.** A fixed score cut-off on BM25 doesn't work, because scores grow with question length.
  I switched to *coverage* (how much of the question the section explains, rare words weighing more), which made the
  refusal bar mean the same thing for every question.
- **Measuring honestly.** My first numbers were on questions I had tuned on (99%). Questions I wrote afterwards scored
  79%, which is the honest figure and showed where the real weakness is: reworded questions.
- **Choosing the sentence.** On a tie, the earlier sentence wins (the handbook states the rule before the details),
  and worked examples are ranked down because their numbers are made up.

### What I would improve with more time

Measure the model check with a real model on both question sets; try embeddings or a hybrid for reworded questions;
learn the refusal bar from data; handle questions that need a calculation (e.g. the hotel limit in Mumbai with the
uplift).

### How I used AI tools

I used **Claude Code** (Anthropic's AI coding assistant) for most of this assignment, and I want to be clear about how:

- **Choosing the level.** I gave it the candidate brief and my background and asked it to compare the five levels.
  It recommended Level 4; I agreed and chose it.
- **Writing the code.** Claude Code read the starter pack and wrote the code in `assistant/` (except `llm.py` and
  the `handbook_path` / `load_handbook` functions, which came with the starter), the tests in
  `tests/test_assistant.py`, and the evaluation scripts in `evaluation/`. I asked it to keep everything simple and
  explainable, with no heavy libraries, which is why BM25 is written out by hand.
- **Research and numbers.** It wrote the test questions, ran the evaluation on six generated handbooks and the
  comparison of variants, and drafted RESEARCH.md from those results. Every number in RESEARCH.md comes from
  `python -m evaluation.evaluate` and `python -m evaluation.compare`, which anyone can re-run.
- **Design decisions.** Several came from the measurements rather than from guesses: dropping title weighting and a
  second refusal rule when they made no difference, and keeping the refusal bar at 0.6 because a lower bar produced
  made-up answers.
- **What I did myself.** I set up the tools (Python, Git, Ollama), generated my data, made the final choices on the
  level and on keeping the model check optional, created the GitHub repository, and recorded the video.

The model check in `assistant/verify.py` was tested only with a fake model, because the Ollama download did not
finish on my connection in time. A real-model run is the first thing I would add.
