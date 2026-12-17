# Cited Book Assistant

A Python terminal program that searches a selected book and shows matching passages with their source locations. This course prototype uses a small synthetic reference book. Answer writing is planned. The current program returns passages and citations.

## Run the demo

Use Python 3.9–3.12. The recorded experiment ran on Python 3.9.6.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt

python assistant.py ask "What is an owl?"
python assistant.py ask "What is a glacier?" --method keyword
python -m unittest discover -s tests -v
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Run the commands from the repository root.

The owl example returns a quotation from line 35 of the sample book. For a longer session, use `python assistant.py chat`. To use your own local book, pass `--book path/to/book.txt` with the `ask` or `chat` command. The loader supports UTF-8 TXT, Markdown and PDFs with extractable text. Scanned pages require OCR. Add `--json` to an `ask` command to inspect the original quote and character offsets.

## How it works

1. [documents.py](documents.py) reads the book, splits it into passages and preserves where each passage came from.
2. [retrieval.py](retrieval.py) ranks passages using keyword overlap or TF-IDF and cosine similarity. Keyword overlap counts shared words. TF-IDF gives words different weights based on how often they appear in the passage and across the book.
3. [assistant.py](assistant.py) takes the question and prints up to three matching passages and citations.
4. [evaluate.py](evaluate.py) chooses cutoffs on six development questions and compares both methods on 24 separate test questions.

## Recorded evaluation

Both methods searched the same 20 synthetic passages. Of 24 test questions, 19 had relevant evidence in the book and five were unsupported.

| Measure | Keyword overlap | TF-IDF |
| --- | ---: | ---: |
| Answerable questions with a relevant passage in the top three | 18/19 | 17/19 |
| Unsupported questions that returned a passage | 0/5 | 1/5 |

In this small pilot the keyword baseline found relevant evidence more often. The exact source text matched in all 44 returned quotation instances. Citation integrity measures where text came from. Relevance measures whether the text helps answer the question. For example, the TF-IDF search returned a baseball bat definition for a question about a championship winner.

- [Synthetic dataset and labels](data/synthetic/) and [dataset description](DATA_CARD.md)
- [Data dictionary](docs/DATA_MODEL.md) and [logical schema](docs/schema.sql)
- [Method and maths](docs/METHOD_AND_EXPERIMENT.md)
- [Results](evidence/revised/summary.json), [per-query comparison](evidence/revised/comparison.csv) and [run manifest](evidence/revised/manifest.json)
- [Automated tests](evidence/revised/tests.txt), [keyword baseline checks](evidence/keyword_baseline_tests.csv) and [functional test log](evidence/revised/functional_test_log.csv)

Run `python evaluate.py` to repeat the comparison. It refreshes the evaluation outputs in `evidence/revised/`. `python scripts/record_evidence.py` refreshes the functional log and terminal examples. Commit or save results before rerunning if you want to keep both versions.

The benchmark uses AI-assisted synthetic text and relevance labels for a single book. Broader evaluation and the [answer-writing experiment](docs/ANSWERING_EXPERIMENT_PLAN.md) are future work. [AI-use disclosure](AI_USE_LOG.md).
