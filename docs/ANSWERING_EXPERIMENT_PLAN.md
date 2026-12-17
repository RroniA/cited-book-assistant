# Next component: answers grounded in retrieved passages

**Planned, not implemented or measured.** The approved goal remains a general assistant for a selected book. No local model, API account or web application was added by this revision.

A retriever finds passages. A pretrained language model composes explanations but can add unsupported claims. Local inference needs suitable hardware, weights and a runtime; an API sends the question and evidence to a service. The permitted environment, availability, privacy, latency and cost should determine the choice. Neither guarantees correct citations, and neither inherently requires training a new model.

## Integration contract

Keep documents.py and retrieval.py. Add answering.py behind an explicit CLI option after selecting a model. Input: question plus numbered retrieved passages and immutable citations. Structured output: answer, citation_ids, and status (answered/needs_clarification/unsupported). Reject unknown citation IDs. Do not replace stored source references with generated page numbers or quotations. Log context, prompt, raw response, model/version, parameters, time and errors.

Draft prompt: “Use only supplied passages. Cite passage IDs for factual claims. If the requested fact is unsupported, say the book provides insufficient information. If multiple meanings are relevant, ask which meaning is intended. Do not claim retrieved passages are exhaustive.” This is not a tested prompt.

Illustrative future seal response: “The book uses seal for a marine mammal [animal passage] and a closure preventing leaks [closure passage]. Which meaning do you mean?” No model produced this example. For the championship question, say the bat definition does not identify a winner. World knowledge would violate the book-only scope.

## Controlled experiment

Compare deterministic quotation-only output against the chosen pretrained model on identical frozen questions and retrieved contexts. This isolates the answer writer; retrieval has its own experiment. Use dev cases for prompt changes. Before a final run, create new synthetic test cases and have relevance/support labels reviewed without seeing outputs. Freeze direct, ambiguous, multi-passage, unsupported-overlapping, missing-evidence and adversarial-source cases.

Measure supported claims/all factual claims; correct citation IDs; actual semantic support per citation; abstention; clarification; latency/cost; and clarity with an identified human rubric/reviewer. Exact quote matching is only mechanical. Semantic support needs judgment or a separately validated evaluator. Report failures and whether the model improves on showing passages. On model/service failure, return the retrieved evidence with a clear failure status.
