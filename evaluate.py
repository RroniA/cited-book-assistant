"""Calibrate passage retrieval on dev queries, then measure separate test queries.

No generated answers. See queries.json for the relevance rubric and limitations.
"""
import csv
import hashlib
import importlib.metadata
import json
import platform
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from assistant import DEFAULT_BOOK
from documents import load_book
from retrieval import PassageIndex

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'evidence/revised'
QUERY_FILE = ROOT / 'data/synthetic/queries.json'
TOP_K = 3
THRESHOLDS = (0.05, 0.08, 0.15, 0.25, 0.4, 0.6)


def metrics(result, relevant, k=TOP_K):
    """Binary relevance at SECTION level; this pilot has one passage per entry."""
    found = [p['section'] for p in result['results']]
    expected = set(relevant)
    hits = len(set(found) & expected)
    ranks = [rank for rank, name in enumerate(found, 1) if name in expected]
    return dict(precision_at_3=hits / k if expected else None,
                recall_at_3=hits / len(expected) if expected else None,
                reciprocal_rank=1 / min(ranks) if ranks else (0.0 if expected else None),
                hit_at_3=int(bool(hits)) if expected else None,
                unsupported_accepted=int(bool(found)) if not expected else None,
                found=found)


def mean_present(rows, name):
    values = [r[name] for r in rows if r[name] is not None]
    return statistics.mean(values) if values else None


def run_cases(index, cases, method, threshold):
    rows, raw = [], []
    for case in cases:
        start = time.perf_counter()
        result = index.search(case['question'], method, TOP_K, threshold)
        elapsed = (time.perf_counter() - start) * 1000
        rows.append(dict(id=case['id'], split=case['split'], category=case['category'],
                         question=case['question'], method=method, threshold=threshold,
                         relevant=case['relevant'], latency_ms=elapsed,
                         **metrics(result, case['relevant'])))
        raw.append(dict(case=case, output=result))
    return rows, raw


def summarize(rows):
    names = ('precision_at_3', 'recall_at_3', 'reciprocal_rank', 'hit_at_3', 'unsupported_accepted')
    return dict(cases=len(rows), answerable=sum(bool(r['relevant']) for r in rows),
                unsupported=sum(not r['relevant'] for r in rows),
                **{name: mean_present(rows, name) for name in names},
                median_search_ms=statistics.median(r['latency_ms'] for r in rows))


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v
                             for k, v in row.items()})


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cases = json.loads(QUERY_FILE.read_text())['cases']
    book = load_book(DEFAULT_BOOK)
    index = PassageIndex(book)
    known = {p['section'] for p in book['chunks']}
    assert len({c['id'] for c in cases}) == len(cases), 'Duplicate query IDs'
    assert all(set(c['relevant']) <= known for c in cases), 'Unknown relevance label'
    dev = [c for c in cases if c['split'] == 'dev']
    test = [c for c in cases if c['split'] == 'test']
    assert dev and test and len(dev) + len(test) == len(cases)
    calibration, chosen = [], {}
    for method in ('keyword', 'tfidf'):
        for threshold in THRESHOLDS:
            rows, _ = run_cases(index, dev, method, threshold)
            scores = summarize(rows)
            objective = scores['reciprocal_rank'] - scores['unsupported_accepted']
            calibration.append(dict(method=method, threshold=threshold,
                                    objective=objective, **scores))
        candidates = [c for c in calibration if c['method'] == method]
        chosen[method] = max(candidates, key=lambda c: (c['objective'], -c['threshold']))['threshold']
    (OUT / 'frozen_config.json').write_text(json.dumps(dict(
        top_k=TOP_K, thresholds=chosen, candidates=THRESHOLDS,
        selection='Maximize dev MRR minus dev unsupported acceptance; tie: smaller threshold.',
        query_sha256=file_hash(QUERY_FILE), book_sha256=book['sha256']), indent=2))
    all_rows, raw, summary = [], [], {}
    for method in ('keyword', 'tfidf'):
        rows, outputs = run_cases(index, test, method, chosen[method])
        all_rows.extend(rows)
        raw.extend(outputs)
        summary[method] = dict(threshold=chosen[method], **summarize(rows))
    text = DEFAULT_BOOK.read_text()
    quoted = [p for run in raw for p in run['output']['results']]
    exact = sum(p['text'] == text[p['char_start']:p['char_end']] for p in quoted)
    files = ['assistant.py', 'documents.py', 'retrieval.py', 'evaluate.py',
             'tests/test_assistant.py', 'data/synthetic/reference_book.txt',
             'data/synthetic/reference_book.source.json', 'data/synthetic/queries.json']
    manifest = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),
                    python=platform.python_version(), platform=platform.platform(),
                    packages={p: importlib.metadata.version(p) for p in ('scikit-learn', 'numpy', 'scipy', 'pypdf')},
                    file_sha256={f: file_hash(ROOT / f) for f in files},
                    sections=book['sections'], passages=len(book['chunks']),
                    vocabulary_terms=len(index.vectorizer.vocabulary_), dev_queries=len(dev), test_queries=len(test),
                    exact_quotes_checked=len(quoted), exact_quotes_matching=exact,
                    limitations=['Synthetic, AI-assisted labels; not independently judged.',
                                 'Same fixed book, disjoint dev/test queries; no corpus-level generalization claim.',
                                 'Warm single-run search timing excludes loading/index construction.',
                                 'No generated answers and no LLM comparison.'])
    for name, value in [('summary', summary), ('raw_outputs', raw), ('manifest', manifest)]:
        (OUT / (name + '.json')).write_text(json.dumps(value, indent=2, ensure_ascii=False))
    write_csv(OUT / 'calibration.csv', calibration)
    write_csv(OUT / 'comparison.csv', all_rows)
    print(json.dumps(summary, indent=2))
    print(f'Exact source quotations: {exact}/{len(quoted)}. Evidence: {OUT}')


if __name__ == '__main__':
    main()
