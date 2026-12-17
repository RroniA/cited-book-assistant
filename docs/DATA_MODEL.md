# Logical data model and field dictionary

The application uses files and Python dictionaries. A database is not required for this size of project. `schema.sql` formalizes the same logical entities; it is a documentation/validation artifact, not a claim of implemented SQLite persistence.

| Entity | Fields and meaning | Constraints / relations |
| --- | --- | --- |
| Document | document_id: full-file SHA-256; title; filename; data_type; source metadata | Current dataset synthetic; one document has many passages |
| Passage | id: deterministic content/location hash; document_id; section; page: 1-based PDF index or null; char_start/end: half-open offsets; line_start/end: inclusive text lines; text; word_count | Exact quote resolves to source. PDF offsets are within extracted page text; TXT offsets are within the whole decoded file |
| Query | id; split: dev/test; category; question | IDs unique; empty questions deliberately allowed as edge cases |
| Judgment | query_id; section | Relevant section names must exist; no judgments means unsupported; pilot has one passage per section |
| Run | run_id; method; threshold; top_k; code/data hashes; package versions; timestamp | Same test dataset across methods; calibrated thresholds recorded |
| Result | run_id; query_id; rank; passage_id; score | Unique rank per query/method; score is similarity, not a probability |

## Preprocessing

Decode UTF-8 or extract readable PDF text; detect headings/pages; create windows up to 160 words with 30 overlap; retain exact locations. Fit TF-IDF on book passages, removing English stop words and retaining unigrams/bigrams. Transform questions with the fitted vectorizer. Keyword baseline uses lowercased alphabetic tokens of at least two letters without stop words. Deduplicate normalized result text and suppress overlapping source windows at search time. Original source files are not changed.

No numeric “zero denominator” applies to the source text. Its analogous cases are an empty book, an empty query, a stopword-only query and unsupported vocabulary; the tests exercise all four. Recall is undefined for an unsupported question and is excluded from answerable-query averages.
