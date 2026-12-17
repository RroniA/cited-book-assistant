"""Read a chosen file and preserve a verifiable reference for each passage."""
import bisect
import hashlib
import io
import json
import re
from pathlib import Path


def split_passages(text, section, page=None, offset=0, full_text=None, max_words=160, overlap=30):
    """Overlapping word windows retain exact source characters."""
    if not 0 <= overlap < max_words:
        raise ValueError('overlap must be smaller than max_words')
    words = list(re.finditer(r'\S+', text))
    full_text = text if full_text is None else full_text
    line_starts = [0] + [m.end() for m in re.finditer('\n', full_text)]
    chunks = []
    for first in range(0, len(words), max_words - overlap):
        last = min(first + max_words, len(words))
        a, b = words[first].start(), words[last - 1].end()
        quote = text[a:b]
        chunk = {'section': section, 'page': page, 'char_start': offset + a,
                 'char_end': offset + b, 'line_start': bisect.bisect_right(line_starts, offset + a),
                 'line_end': bisect.bisect_right(line_starts, offset + b - 1),
                 'text': quote, 'word_count': last - first}
        identity = f'{section}:{page}:{offset + a}:{quote}'
        chunk['id'] = hashlib.sha256(identity.encode()).hexdigest()[:12]
        chunks.append(chunk)
        if last == len(words):
            break
    return chunks


def read_book(data, filename, metadata=None):
    """Read UTF-8 TXT/MD with optional # headings, or readable PDF. No online upload."""
    metadata = metadata or {}
    suffix = Path(filename).suffix.lower()
    title = metadata.get('title', Path(filename).stem)
    chunks = []
    if suffix in ('.txt', '.md'):
        try:
            text = data.decode('utf-8-sig')
        except UnicodeDecodeError as exc:
            raise ValueError('Save this text file as UTF-8, then try again.') from exc
        headings = list(re.finditer(r'(?m)^#{1,3} (.+?)\r?$', text))
        spans = []
        if headings:
            if text[:headings[0].start()].strip():
                spans.append(('Introduction', 0, headings[0].start()))
            for i, h in enumerate(headings):
                end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
                spans.append((h.group(1).strip(), h.end(), end))
        else:
            spans = [('Text', 0, len(text))]
        for section, a, b in spans:
            chunks.extend(split_passages(text[a:b], section, offset=a, full_text=text))
        pages = None
    elif suffix == '.pdf':
        from pypdf import PdfReader
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted and reader.decrypt('') == 0:
                raise ValueError('This PDF needs a password. Use an unlocked copy.')
            for n, page in enumerate(reader.pages, 1):
                chunks.extend(split_passages(page.extract_text() or '', 'PDF text', page=n))
            pages = len(reader.pages)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError('Could not read this PDF. Try a readable PDF or UTF-8 text file.') from exc
    else:
        raise ValueError('Choose a PDF, TXT or Markdown file.')
    if not chunks or not any(re.search(r'\w{2,}', c['text']) for c in chunks):
        raise ValueError('No readable text found. Scanned PDFs need OCR, which is not supported yet.')
    for c in chunks:
        c['source_title'] = title
        c['source_url'] = metadata.get('source_url', '')
        original = metadata.get('entry_sources', {}).get(c['section'])
        if original:
            c['original_entry_lines'] = [original['original_line_start'], original['original_line_end']]
        location = (f"PDF page {c['page']}" if c['page'] else
                    f"{c['section']}, excerpt lines {c['line_start']}-{c['line_end']}")
        c['citation'] = title + ' | ' + location
    return {'title': title, 'filename': Path(filename).name,
            'sha256': hashlib.sha256(data).hexdigest(), 'pages': pages,
            'sections': len({c['section'] for c in chunks}), 'chunks': chunks,
            'source_url': metadata.get('source_url', '')}


def load_book(path):
    path = Path(path)
    sidecar = path.with_suffix('.source.json')
    metadata = json.loads(sidecar.read_text()) if sidecar.exists() else None
    data = path.read_bytes()
    # A sidecar may contain just a title; verify a checksum when one is supplied.
    expected_hash = (metadata or {}).get('excerpt_sha256')
    if expected_hash and expected_hash != hashlib.sha256(data).hexdigest():
        raise ValueError('The book differs from its source record. Update the source record after checking the change.')
    return read_book(data, path.name, metadata)
