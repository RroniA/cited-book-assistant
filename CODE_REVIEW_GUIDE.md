# Review the code in this order

Read this with the terminal open. You do not need to understand scikit-learn's internal implementation to explain what this program asks it to do.

1. **`assistant.py`**: find `DEFAULT_BOOK`. Follow `main()` from parsed arguments to `load_book`, `PassageIndex`, `search`, then `display`. `--book` chooses a local file. The default CLI thresholds are TF-IDF 0.15 and keyword 0.40, chosen on dev queries. `--json` shows exact machine-readable results.
2. **`documents.py`**: follow `read_book`. Text headings create sections; PDF extraction creates pages. `split_passages` creates windows, saving the original characters and their positions. A hash identifies content. `load_book` optionally verifies the book checksum. No network upload occurs.
3. **`retrieval.py`**: `keywords` removes common English words. The baseline score is unique query-word overlap divided by the number of unique query words. `PassageIndex.__init__` fits the TF-IDF vocabulary and weights once from the book. `search` transforms the question using those same weights, computes cosine similarity, ranks, applies the threshold, removes repeated/overlapping evidence and returns up to three passages.
4. **`evaluate.py`**: read `metrics`, then `main`. Six development cases choose a threshold for each method from a fixed grid. Twenty-four other cases measure performance. Read the raw outputs alongside the summary; do not explain only the average.
5. **Tests**: `tests/test_assistant.py` checks source integrity, formats, validation and deterministic behavior. `scripts/record_evidence.py` captures the real CLI and a separate expected/actual functional log. An accepted unsupported question is retained as a failure, even when the unit tests pass.

## Trace one result

Run `.venv/bin/python assistant.py ask "What is an owl?" --json`. Find the `Owl` entry, its score, `char_start`, `char_end`, `line_start`, `line_end` and `citation`. In Python, `book_text[char_start:char_end]` is the exact quote. `generated_answer` is `null`: there is no hidden answer-writing model.

## Important details you should be able to explain

- TF-IDF weights unusual words more strongly, but normalization and spelling can hurt ranking. The current vectorizer uses single words and two-word phrases. English tokenization, no stemming and no semantic embeddings are limitations.
- The keyword baseline may tie for multiple passages. Stable passage IDs break ties; this is reproducible but not semantic reasoning.
- A threshold is a cutoff on a similarity score. It is not “15% correct” and one cutoff cannot guarantee answerability.
- Duplicate passage text is collapsed to the first ranked occurrence. Its retained citation still resolves to one real location. Overlapping windows are not printed as separate evidence for the same region.
- The text has no validated medical, historical or encyclopedic authority. It is controlled test input required by the course.
- An AI-generated answer would need a new module and a separate factual-support evaluation. Checking whether quoted characters exist cannot establish whether the claim follows them.

Try changing a question, not the test labels, to explore behavior. Preserve this recorded run before modifying the algorithm. Any future improvement should be assessed on fresh reviewed test queries.
