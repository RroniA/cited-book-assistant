# Method, mathematics and experiment

The relevant course sources are the downloaded **NLP, Search, Matching and Embeddings** deck (TF-IDF, cosine, RAG, relevance labels and ranking metrics), **Machine Learning Foundations and Evaluation** (baseline, disjoint development/test evaluation, leakage and interpretation), and **Recommender Systems and Ranking** (ranking metrics).

## Task and hypothesis

Given a selected book and a query, rank passages that directly support the requested information. The hypothesis, fixed for this pilot, is that TF-IDF improves top-ranked relevance over transparent keyword overlap. The result did not support the hypothesis on this constructed test set. This is a comparison of retrieval methods, not a generative language-model experiment.

## Baseline

Let Q be the set of non-stopword alphabetic query tokens and D the same set for a passage. Score = |Q intersection D| / |Q|. An empty Q returns no match. This uses no fitted weights. For query `curly coat`, a passage containing both words scores 2/2=1; one containing only `coat` scores 1/2=0.5. Ranking ties are broken by stable passage IDs, not understanding.

## Statistical NLP method

For term t, passage d and N passages:

```
tf(t,d) = count of t in d
idf(t) = ln((1 + N) / (1 + df(t))) + 1
v(t,d) = tf(t,d) * idf(t)
x(d) = v(d) / ||v(d)||_2
cosine(q,d) = x(q) dot x(d)
```

The vectorizer uses scikit-learn's smoothed IDF, raw term counts, English stop words, one-word and two-word features, and L2 normalization. The book is the fixed reference corpus on which vocabulary and IDF are fitted, not supervised training examples. The query uses the same fitted vocabulary. Words absent from it contribute no feature. A zero query vector yields zero similarity. Cosine values are not probabilities of correctness. Headings are not vectorized separately; this can hurt short headword lookups.

No neural model is trained. TF-IDF is a statistical text representation plus a similarity rule; it should not be described as an LLM or semantic understanding. The later generative stage can use a pretrained model; its experiment will need explicit model identity, settings and raw outputs.

## Controlled protocol

Twenty fixed synthetic passages. Thirty AI-assisted query/relevance cases: 6 development, 24 test. Every method uses the same book, top-k=3, test cases and binary section relevance. Threshold candidates: 0.05, 0.08, 0.15, 0.25, 0.40, 0.60. Choose each method's threshold using dev MRR minus dev unsupported-acceptance rate; ties choose the smaller threshold. The candidates and rule were written before the first benchmark. Test results were not used to tune the method. Identical runs were repeated while checking evidence capture; they are not independent experiments.

A statistical model can perform worse than a rule, and this pilot does. Do not adjust the labels or hide that result. Future development must use dev cases; new reviewed held-out queries are needed before another final claim.

## Metrics

For answerable queries only: P@3 = relevant returned / 3 (unused slots count as zero); R@3 = relevant returned / all relevant; Hit@3 = whether any relevant passage appears; reciprocal rank = 1 / position of first relevant result, or zero. Report their means. P@3 can be at most 1/3 for a query with exactly one relevant entry, even if it is found correctly. This is why Hit@3 and MRR are also reported.

For unsupported queries: acceptance = whether any passage was returned. This is a retrieval false acceptance, not a hallucinated generated answer. Such queries have no defined recall and are excluded from relevance averages. Source integrity separately checks whether quotation characters equal their referenced source slice. Search latency is warm, single-pass wall time, excludes load/index time, and is not a robust speed benchmark.

## Limits

Small synthetic corpus, AI-assisted labels, no independent human judgment, no confidence intervals or significance claim. Query splits share a corpus and topics; no unseen-book generalization is demonstrated. The prototype has neither semantic answerability checks nor generated answers. Exact citations cannot establish semantic support. See the actual raw results before explaining any aggregate.
