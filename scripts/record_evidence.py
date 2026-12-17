"""Capture actual CLI outputs and an expected/actual functional log."""
import csv
import io
import json
import subprocess
import sys
from pathlib import Path
# Allow the documented command: python scripts/record_evidence.py.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from assistant import DEFAULT_BOOK
from documents import load_book, read_book
from retrieval import PassageIndex

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/revised'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    checks = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                            cwd=ROOT, text=True, capture_output=True)
    (OUT / 'tests.txt').write_text(checks.stdout + checks.stderr)
    if checks.returncode:
        raise SystemExit('Tests failed. See evidence/revised/tests.txt')
    questions = {
        'poodle': 'What is a poodle?',
        'owl': 'What is an owl?',
        'breeds': 'What dog breeds are described?',
        'ambiguity': 'What is a seal?',
        'unsupported_overlap': 'Who won the 2025 baseball championship?',
        'unsupported': 'What is quantum entanglement?',
        'typo': 'What is a glacer?',
    }
    for name, question in questions.items():
        args = ['assistant.py', 'ask', question]
        result = subprocess.run([sys.executable] + args, cwd=ROOT, text=True, capture_output=True, check=True)
        transcript = '$ .venv/bin/python assistant.py ask ' + json.dumps(question) + '\n' + result.stdout
        (OUT / (name + '.txt')).write_text(transcript)
    index = PassageIndex(load_book(DEFAULT_BOOK))
    rows = []

    def check(case, expected, actual, passed):
        rows.append(dict(case=case, expected=expected, actual=actual, result='PASS' if passed else 'FAIL'))

    r = index.search('What is an owl?', threshold=0.15)
    actual = r['results'][0]['section']
    check('normal lookup', 'Top entry Owl; generated answer null',
          f'Top entry {actual}; generated answer {r["generated_answer"]}', actual == 'Owl' and r['generated_answer'] is None)
    for question in ['', 'the and is', 'quantum entanglement']:
        actual = len(index.search(question, threshold=0.15)['results'])
        check('empty/absent query: ' + repr(question), '0 passages', str(actual) + ' passages', actual == 0)
    book = read_book(b'# One\nA seal rests on ice.\n# Two\nA seal rests on ice.', 'duplicate.txt')
    actual = len(PassageIndex(book).search('seal')['results'])
    check('duplicate content', '1 distinct passage', str(actual) + ' distinct passages', actual == 1)
    actual = sorted(p['section'] for p in index.search('seal', threshold=0.15)['results'])
    check('ambiguous word', 'Both seal meanings', json.dumps(actual), actual == ['Seal: animal', 'Seal: closure'])
    try:
        read_book(b'', 'empty.txt')
        actual = 'accepted'
    except ValueError:
        actual = 'ValueError'
    check('zero-data book', 'ValueError', actual, actual == 'ValueError')
    try:
        load_book(ROOT / 'data/synthetic/no-such-book.txt')
        actual = 'accepted'
    except FileNotFoundError:
        actual = 'FileNotFoundError'
    check('missing book', 'FileNotFoundError', actual, actual == 'FileNotFoundError')
    # Known limitation: a valid source passage does not make a question answerable.
    actual = len(index.search(questions['unsupported_overlap'], threshold=0.15)['results'])
    check('unsupported overlapping question', '0 passages supporting championship winner',
          str(actual) + ' passages returned; none names the winner', actual == 0)
    with (OUT / 'functional_test_log.csv').open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f'Unit checks passed. Functional checks: {sum(r["result"] == "PASS" for r in rows)}/{len(rows)}; known failures retained.')


if __name__ == '__main__':
    main()
