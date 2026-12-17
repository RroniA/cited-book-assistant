# Current dataset

**Synthetic General Reference — Test Edition**, created 8 December 2026 with Codex assistance. Twenty original short entries cover animals, dog breeds, ambiguous words, geography and government vocabulary. The text is not copied from Webster, Darwin or another book, and is not a verified encyclopedia. It contains no personal data.

Files: `data/synthetic/reference_book.txt`, its `.source.json` provenance/checksum record, and `queries.json`. One entry becomes one passage in this pilot; large uploaded books may produce overlapping windows of up to 160 words with 30-word overlap. Headings identify sections; bodies retain exact source offsets.

There are 30 synthetic questions: 6 development and 24 test. Each has an ID, category, split, question and relevant section names. Empty relevance means the source does not answer the question. The rubric is in `queries.json`. Questions and labels were authored together with the text; no independent annotation or inter-rater agreement is claimed. Several test questions share terms or topics with dev questions. This is query separation, not book/topic separation.

Do not use this small constructed dataset to claim real-book accuracy. For another final experiment, obtain independent human relevance review and add unseen synthetic documents and queries before tuning further.

The previous real Webster excerpt and Darwin experiment remain historical. They are not the revised assignment dataset because the new data instruction explicitly says synthetic data only.
