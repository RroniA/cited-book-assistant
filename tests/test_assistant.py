"""Behavior and integrity tests. Retrieval metrics are measured by evaluate.py."""
import io
import json
import tempfile
import unittest
from pathlib import Path
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
from assistant import DEFAULT_BOOK
from documents import load_book, read_book, split_passages
from retrieval import PassageIndex
from evaluate import metrics


class RetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = load_book(DEFAULT_BOOK)
        cls.index = PassageIndex(cls.book)
        cls.text = DEFAULT_BOOK.read_text()

    def test_every_quote_resolves_to_source_offsets_and_lines(self):
        lines = self.text.splitlines(keepends=True)
        for c in self.book['chunks']:
            self.assertEqual(c['text'], self.text[c['char_start']:c['char_end']])
            self.assertIn(c['text'], ''.join(lines[c['line_start'] - 1:c['line_end']]))
            self.assertLessEqual(c['word_count'], 160)

    def test_specific_lookup_without_generated_answer(self):
        for method in ('tfidf', 'keyword'):
            r = self.index.search('What is a poodle?', method)
            # Keyword overlap ties when another entry also mentions poodle.
            matches = [c for c in r['results'] if c['section'] == 'Poodle']
            self.assertEqual(len(matches), 1)
            self.assertIn('curly coat', matches[0]['text'])
            self.assertIsNone(r['generated_answer'])

    def test_missing_words_and_empty_questions(self):
        for question in ('', 'the and is', 'How do I configure a wireless router?'):
            for method in ('tfidf', 'keyword'):
                self.assertEqual(self.index.search(question, method)['results'], [])

    def test_ambiguous_bat_retains_both_meanings(self):
        sections = {c['section'] for c in self.index.search('What is a bat?')['results']}
        self.assertEqual(sections, {'Bat: animal', 'Bat: sports'})

    def test_duplicate_passages_do_not_fill_result_positions(self):
        book = read_book(b'# One\nA seal rests on ice.\n# Two\nA seal rests on ice.', 'duplicate.txt')
        self.assertEqual(len(PassageIndex(book).search('seal')['results']), 1)

    def test_ranking_is_repeatable(self):
        self.assertEqual(self.index.search('dog breeds'), self.index.search('dog breeds'))

    def test_different_text_has_no_dictionary_assumptions(self):
        book = read_book(b'# Boats\nA sailboat uses wind to move across water.\n# Trains\nTrains run on railway tracks.', 'transport.txt')
        found = PassageIndex(book).search('sailboat')
        self.assertEqual(found['results'][0]['section'], 'Boats')
        self.assertIn('transport', found['results'][0]['citation'])

    def test_pdf_quotes_map_to_extracted_page_characters(self):
        writer = PdfWriter()
        page = writer.add_blank_page(width=300, height=200)
        font = DictionaryObject({NameObject('/Type'): NameObject('/Font'),
                                 NameObject('/Subtype'): NameObject('/Type1'),
                                 NameObject('/BaseFont'): NameObject('/Helvetica')})
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'):
             DictionaryObject({NameObject('/F1'): writer._add_object(font)})})
        stream = DecodedStreamObject()
        stream.set_data(b'BT /F1 12 Tf 20 100 Td (A synthetic sailboat uses wind.) Tj ET')
        page[NameObject('/Contents')] = writer._add_object(stream)
        output = io.BytesIO()
        writer.write(output)
        data = output.getvalue()
        book = read_book(data, 'synthetic.pdf')
        extracted = PdfReader(io.BytesIO(data)).pages[0].extract_text()
        for c in book['chunks']:
            self.assertEqual(c['page'], 1)
            self.assertEqual(c['text'], extracted[c['char_start']:c['char_end']])
            self.assertIn('PDF page 1', c['citation'])

    def test_bad_and_zero_data_files(self):
        for data, name in [(b'', 'empty.txt'), (b'hello', 'image.png'),
                           (b'\xff\xfe', 'bad.txt'), (b'invalid PDF', 'bad.pdf')]:
            with self.assertRaises(ValueError):
                read_book(data, name)
        with self.assertRaises(ValueError):
            PassageIndex(read_book(b'the and is', 'stopwords.txt'))

    def test_invalid_parameters(self):
        for kwargs in ({'threshold': -1}, {'threshold': float('nan')},
                       {'top_k': 0}, {'top_k': 1.5}, {'method': 'magic'}):
            with self.assertRaises(ValueError):
                self.index.search('poodle', **kwargs)
        with self.assertRaises(ValueError):
            split_passages('a test', 'test', max_words=10, overlap=10)

    def test_sidecar_checksums_and_optional_title(self):
        with tempfile.TemporaryDirectory() as temp:
            book = Path(temp) / 'book.txt'
            book.write_text('A synthetic sailboat uses wind.')
            sidecar = book.with_suffix('.source.json')
            sidecar.write_text(json.dumps({'title': 'My test book'}))
            self.assertEqual(load_book(book)['title'], 'My test book')
            sidecar.write_text(json.dumps({'excerpt_sha256': 'wrong'}))
            with self.assertRaises(ValueError):
                load_book(book)

    def test_metric_denominators_and_unsupported_cases(self):
        result = {'results': [{'section': 'A'}, {'section': 'B'}]}
        measured = metrics(result, ['B', 'C'])
        self.assertEqual(measured['precision_at_3'], 1 / 3)
        self.assertEqual(measured['recall_at_3'], 1 / 2)
        self.assertEqual(measured['reciprocal_rank'], 1 / 2)
        self.assertEqual(metrics(result, [])['unsupported_accepted'], 1)
        self.assertIsNone(metrics(result, [])['recall_at_3'])


if __name__ == '__main__':
    unittest.main()
