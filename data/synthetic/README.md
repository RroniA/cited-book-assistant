# Synthetic test input

The authoritative input is reference_book.txt; its source record identifies AI-assisted authorship and the file checksum. queries.json stores the relevance rubric, questions, splits and expected relevant entries.

passages.csv is a derived structured view of all 20 loaded passages, including exact source text, locations and citations. Regenerate it from the project directory with `.venv/bin/python scripts/export_data.py`. It is for inspection; the application loads the source file directly. Field definitions are in docs/DATA_MODEL.md. All content is synthetic, not personal data or copied book text.
