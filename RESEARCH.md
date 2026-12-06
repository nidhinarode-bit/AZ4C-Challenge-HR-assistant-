# Research note

The goal that shaped every choice: **a wrong answer is worse than no answer.** So I measured two things separately:
how often the assistant answers a covered question correctly, and how often it makes up an answer to a question the
handbook does not cover. I tuned to keep the second at zero first, then pushed the first up.

**How I measured.** `data/generate.py` builds the handbook from a seed, so I generated my own handbook plus five more
with different numbers (same sections, as the hidden test promises) and ran every question on all six
(`python -m evaluation.evaluate`). The right answers are computed from each handbook's numbers, so nothing is typed in
by hand. A question counts as right only if the section number matches **and** every expected number is in the answer,
checked the same way as the sample tests.

## 1. Chunking: how I split the handbook

| Option | How it works | Good for | Problem I found |
| --- | --- | --- | --- |
| By section heading (`### 4.2 …`) | One search document per numbered section; tables turned into sentences that keep their column names ("Grade: G2; Hotel limit per night: ₹4,000.") | The answer must name a section, and each section is one topic | Long sections share words with many questions; fixed by how sentences are picked, not by splitting |
| Fixed size (60 words, 20 overlap) | Windows across the whole text, labelled with the section most of their words come from | Very long documents with no structure | A window often holds the end of one section and the start of the next: wrong section, and 17% made-up answers on held-out questions |

**I chose:** section headings, **because** the handbook is already cut into numbered topics and the grader checks
that number. Fixed-size chunks scored lower everywhere (table below).

## 2. Retrieval: how I find the right section

| Option | How it works | Good for | Problem I found |
| --- | --- | --- | --- |
| Keyword (BM25) | Scores sections by shared words, rare words counting more ([Robertson & Zaragoza, 2009](https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf)) | Exact terms: "G2", "earned leave", section names; explainable scores | Misses everyday wording: "dad" vs "paternity", "mediclaim" vs "health insurance" |
| Vector search (embeddings) | Compares meaning vectors (e.g. sentence-transformers) | Reworded questions | Numbers and grade codes carry little meaning in vectors; needs PyTorch (~1 GB), which I could not install on my connection in time. **Not tested**, so I make no claim about its accuracy |
| Hybrid | Both, results merged | Usually the best of both | Same install cost; more to explain |

**I chose:** BM25, written out in `assistant/bm25.py` (about 40 lines, no library), plus a short list of HR synonyms
(`assistant/text.py`) to close the wording gap. Synonyms gained **25 points** on the tuning set (74% → 99%) and
removed made-up answers there (10% → 0%).

## 3. Stopping made-up answers

- **Coverage check.** For the best section I compute *coverage*: the share of the question's words (or their synonyms)
  found in that section, with rare words weighing more. A word the handbook never uses weighs the most: "gym" in
  "Does the company pay for my gym?" is the whole point of the question. Below 0.6 coverage the reply is
  "Please ask HR". The bar is the main trade-off (held-out questions):

  | Coverage bar | Covered questions answered right | Made-up answers |
  | --- | --- | --- |
  | 0.4 | 96% | **17%** |
  | **0.6 (chosen)** | **79%** | **0%** |
  | 0.8 | 50% | 0% |

- **Quotes only.** The answer is the handbook's own sentence(s), so the assistant cannot state a number the
  handbook doesn't have.
- **Superseded policies.** Appendix A is never indexed, so it can never be the answer.
- **Trick questions.** Numbers typed in the question ("approve 100 days") and instruction words ("ignore your
  rules") are dropped before searching, and the answer is always a quote, so the claim cannot leak into it.
- **Model for borderline questions (0.35 ≤ coverage < 0.6).** The rules refuse too often on reworded questions
  (21% of covered held-out questions). For those only, `assistant/verify.py` shows a model the one best section and
  asks whether it answers the question and which sentences say so. The model judges; it never writes the answer. A
  sentence is kept only if it really is in the section, and any failure (no model, bad JSON, invented quote) gives
  "Please ask HR". _Status: tested with a fake model in `tests/`; the run with a real model is in section 4 if it
  finished in time._

## 4. My test set and my accuracy

My test set is in `evaluation/eval_set.py`: 57 tuning questions and 30 held-out questions I wrote **after** tuning and
never tuned on. Both cover direct, reworded, two-part, trick, superseded-policy and not-covered questions. Each is run
on 6 handbooks. Rules only (no model):

| Measure | Tuning set (57 × 6) | Held-out set (30 × 6) |
| --- | --- | --- |
| Questions | 342 | 180 |
| Right fact and right section | 280 / 282 | 114 / 144 |
| Right section | 280 / 282 | 114 / 144 (never a wrong section) |
| Not covered: said "ask HR" | 60 / 60 | 36 / 36 |
| Covered, but said "ask HR" by mistake | 0 / 282 | 30 / 144 |

All variants (`python -m evaluation.compare`):

| Variant | Set | Right section + fact | Refused by mistake | Not covered: ask HR | Made-up answers |
|---|---|---|---|---|---|
| final design | tuning | 99% | 0% | 100% | 0% |
| final design | held-out | 79% | 21% | 100% | 0% |
| no synonyms | tuning | 74% | 19% | 90% | 10% |
| no synonyms | held-out | 75% | 25% | 100% | 0% |
| coverage bar 0.4 | tuning | 99% | 0% | 100% | 0% |
| coverage bar 0.4 | held-out | 96% | 4% | 83% | 17% |
| coverage bar 0.8 | tuning | 89% | 9% | 100% | 0% |
| coverage bar 0.8 | held-out | 50% | 50% | 100% | 0% |
| fixed-size chunks | tuning | 87% | 0% | 100% | 0% |
| fixed-size chunks | held-out | 67% | 26% | 83% | 17% |

Two ideas I tried and **removed** because they changed nothing once the rest was in place: repeating section titles
to weigh them more, and a second refusal rule ("no more than a third of the question's words missing").

**The questions it gets wrong, and why:**
- Reworded questions whose key words the handbook never uses ("I *forgot* to mark attendance, can I *fix* it?",
  "*Above what distance* can I fly?", "Do I *repay* my joining bonus if I *quit early*?"). In every one the right
  section was ranked first; the coverage check refused because too many words were unknown. This is what the model
  check is for.
- "Can I work from home on Friday?" when Friday is the anchor day: 20.3 *Wellbeing Fridays* and 5.1 *Hybrid work*
  match equally, and BM25 prefers 20.3.

**What I would try next:** run the model check on a real model and measure it on both sets; try embeddings for the
reworded questions once I can install them; learn the coverage bar from data instead of choosing it from three values.
