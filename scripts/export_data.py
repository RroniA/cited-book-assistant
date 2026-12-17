"""Export the loaded synthetic passages as a readable structured dataset."""
import csv
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from assistant import DEFAULT_BOOK
from documents import load_book

book = load_book(DEFAULT_BOOK)
fields = ['id', 'document_sha256', 'section', 'page', 'char_start', 'char_end',
          'line_start', 'line_end', 'word_count', 'text', 'citation']
path = DEFAULT_BOOK.with_name('passages.csv')
with path.open('w', newline='', encoding='utf-8') as handle:
    writer = csv.DictWriter(handle, fieldnames=fields)
    writer.writeheader()
    for passage in book['chunks']:
        row = dict(passage, document_sha256=book['sha256'])
        writer.writerow({field: row.get(field) for field in fields})
print(f'Exported {len(book["chunks"])} passages to {path}')
