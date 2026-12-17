"""Select matching passages. This module never writes a generated answer."""
import re
import math
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def keywords(text):
    return {w for w in re.findall(r'[a-z]{2,}', text.lower()) if w not in ENGLISH_STOP_WORDS}


class PassageIndex:
    def __init__(self, book):
        self.book = book
        self.chunks = book['chunks']
        # A vector is a list of word/phrase weights for a passage.
        # Common English words are removed. Single words and two-word phrases remain.
        self.vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1, 2))
        try:
            self.matrix = self.vectorizer.fit_transform(c['text'] for c in self.chunks)
        except ValueError as exc:
            raise ValueError('The file has no searchable vocabulary after text filtering.') from exc

    def search(self, question, method='tfidf', top_k=3, threshold=0.08):
        if method not in ('tfidf', 'keyword'):
            raise ValueError('Unknown retrieval method')
        if (not isinstance(top_k, int) or isinstance(top_k, bool) or not 1 <= top_k <= 10
                or not math.isfinite(threshold) or not 0 <= threshold <= 1):
            raise ValueError('Use 1–10 results and a threshold between 0 and 1')
        if not question.strip() or not keywords(question):
            scores = [0.0] * len(self.chunks)
        elif method == 'tfidf':
            # Apply the SAME vocabulary to the question, then compare its vector
            # with every passage vector. This ranks text; it does not interpret it.
            scores = cosine_similarity(self.vectorizer.transform([question]), self.matrix)[0]
        else:
            query_words = keywords(question)
            scores = [len(query_words & keywords(c['text'])) / len(query_words) for c in self.chunks]
        # Highest score first. The ID resolves ties consistently between runs.
        order = sorted(range(len(scores)), key=lambda i: (-float(scores[i]), self.chunks[i]['id']))
        results = []
        seen_text = set()
        for i in order:
            score = float(scores[i])
            if score <= 0 or score < threshold:
                continue
            chunk = self.chunks[i]
            # Duplicate source content should not consume several result positions.
            fingerprint = ' '.join(chunk['text'].lower().split())
            if fingerprint in seen_text:
                continue
            if any(c['section'] == chunk['section'] and c['page'] == chunk['page'] and
                   min(c['char_end'], chunk['char_end']) > max(c['char_start'], chunk['char_start'])
                   for c in results):
                continue  # Avoid presenting overlapping windows as separate evidence.
            results.append(dict(chunk, score=round(score, 6)))
            seen_text.add(fingerprint)
            if len(results) == top_k:
                break
        return {'question': question, 'method': method, 'threshold': threshold,
                'status': 'passages_found' if results else 'no_match',
                'message': 'Retrieved passages — no generated answer.' if results else
                           'No passage reached the current matching threshold.',
                'results': results, 'source_title': self.book['title'], 'generated_answer': None}
