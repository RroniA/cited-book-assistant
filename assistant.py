"""Small CLI. Reading and retrieval live in their own readable modules."""
import argparse
import json
import textwrap
from pathlib import Path
from documents import load_book
from retrieval import PassageIndex

ROOT = Path(__file__).resolve().parent
DEFAULT_BOOK = ROOT / 'data/synthetic/reference_book.txt'


def display(result, preview=False):
    print('\nQUESTION:', result['question'])
    print('\n' + result['message'])
    print('Scores show word similarity, not answer correctness.')
    if preview:
        print('Passage previews below. Omit --preview to print each complete passage.')
    for rank, c in enumerate(result['results'], 1):
        print(f"\n[{rank}] {c['section']}   similarity {c['score']:.3f}")
        words = c['text'].split()
        quote = ' '.join(words[:45]) + ' [...]' if preview and len(words) > 45 else ' '.join(words)
        # Reflowing whitespace is only a display choice. JSON retains the exact quote.
        print(textwrap.fill(quote, width=82))
        if preview:
            location = f"PDF page {c['page']}" if c['page'] else f"excerpt lines {c['line_start']}-{c['line_end']}"
            print('SOURCE:', c['section'] + ', ' + location)
        else:
            print(textwrap.fill('SOURCE: ' + c['citation'], width=88))


def main():
    parser = argparse.ArgumentParser(description='Find cited passages in a chosen book')
    parser.add_argument('command', choices=['chat', 'ask', 'build'])
    parser.add_argument('question', nargs='?')
    parser.add_argument('--book', type=Path, default=DEFAULT_BOOK)
    parser.add_argument('--method', choices=['tfidf', 'keyword'], default='tfidf')
    parser.add_argument('--top-k', type=int, default=3)
    parser.add_argument('--threshold', type=float, default=None,
                        help='Default: TF-IDF 0.15, keyword 0.40, selected on synthetic dev queries')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--preview', action='store_true', help='Print 45-word previews for a short terminal demo')
    args = parser.parse_args()
    if args.threshold is None:
        args.threshold = {'tfidf': 0.15, 'keyword': 0.4}[args.method]
    try:
        index = PassageIndex(load_book(args.book))
        if args.command == 'build':
            print(json.dumps({'title': index.book['title'], 'chunks': len(index.chunks),
                              'sections': index.book['sections'],
                              'vocabulary_terms': len(index.vectorizer.vocabulary_),
                              'sha256': index.book['sha256'], 'generated_answers': False}, indent=2))
            return
        if args.command == 'ask':
            if not args.question:
                parser.error('ask needs a quoted question')
            result = index.search(args.question, args.method, args.top_k, args.threshold)
            print(json.dumps(result, indent=2, ensure_ascii=False)) if args.json else display(result, args.preview)
            return
        print('Cited Book Assistant — passage retrieval')
        print('Book:', index.book['title'])
        print('Try: What are dogs? / What is a poodle? / What is a bat? / quit')
        print('Default dataset: synthetic reference text for software testing.')
        while True:
            try:
                question = input('\nQuestion: ').strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if question.lower() in ('quit', 'exit'):
                break
            if question:
                display(index.search(question, args.method, args.top_k, args.threshold), args.preview)
    except (ValueError, OSError) as exc:
        parser.exit(1, f'Could not search the book: {exc}\n')


if __name__ == '__main__':
    main()
