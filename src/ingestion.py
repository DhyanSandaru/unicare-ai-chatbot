"""Load reviewed knowledge cards and selected pages of local KDU PDFs."""
import json
import re
from urllib.parse import urlsplit

from config import PDF_MANIFEST, SOURCE_FILE

INTAKE_REFERENCE = re.compile(
    r'\b(?:intake|batch|cohort)\s*[-#:]?\s*\d+\b|\b\d+(?:st|nd|rd|th)?\s+(?:intake|batch|cohort)\b',
    re.IGNORECASE,
)


def matches_audience(query, terms, programme_terms=(), *, intake_unverified=False):
    normalized = ' '.join(query.split())
    if intake_unverified and INTAKE_REFERENCE.search(normalized):
        return False

    def matches(term):
        flags = 0 if term.isupper() and len(term) <= 3 else re.IGNORECASE
        return re.search(r'\b' + re.escape(term) + r'\b', normalized, flags)

    return all(matches(term) for term in terms) and (
        not programme_terms or any(matches(term) for term in programme_terms)
    )


def validate_source(doc, *, pdf=False):
    required = ('id', 'title', 'source', 'scope', 'applicability', 'section', 'publication')
    if any(not isinstance(doc.get(key), str) or not doc[key].strip() for key in required):
        raise ValueError(f'Missing source metadata: {doc.get("id", "<no id>")}')
    if doc['scope'] == 'synthetic' and not pdf:
        if doc.get('url') is not None or not doc.get('location'):
            raise ValueError(f'Synthetic example {doc["id"]} must have a local source location')
        return
    url = urlsplit(doc.get('url') or '')
    if url.scheme != 'https' or not url.hostname:
        raise ValueError(f'Expected an HTTPS source URL for {doc["id"]}')
    official_kdu = url.hostname == 'kdu.ac.lk' or url.hostname.endswith('.kdu.ac.lk')
    if doc['scope'] not in ('general', 'national', 'kdu') or 'institution' in doc:
        raise ValueError(f'Unsupported evidence scope for {doc["id"]}')
    if (pdf and doc['scope'] != 'kdu') or (doc['scope'] == 'kdu' and not official_kdu):
        raise ValueError(f'Expected an official KDU source for {doc["id"]}')
    if pdf and doc.get('topics') and not doc.get('summary', '').strip():
        raise ValueError(f'{doc["id"]} needs a reviewed summary to answer institutional questions')
    if pdf and 'summary_page' in doc and doc['summary_page'] not in doc['pages']:
        raise ValueError(f'{doc["id"]} summary must cite an indexed PDF page')
    for key in ('audience_terms', 'programme_terms'):
        terms = doc.get(key, [])
        if not isinstance(terms, list) or any(not isinstance(x, str) or not x.strip() for x in terms):
            raise ValueError(f'Invalid {key} for {doc["id"]}')


def pdf_pages(doc, directory):
    from pypdf import PdfReader

    path = (directory / doc['file']).resolve()
    if not path.is_relative_to(directory) or path.suffix.casefold() != '.pdf':
        raise ValueError(f'{doc["id"]} must point to a local PDF under {directory}')
    reader = PdfReader(path)
    pages = doc['pages']
    if not pages or any(type(number) is not int or not 1 <= number <= len(reader.pages) for number in pages):
        raise ValueError(f'{doc["id"]} requires valid, 1-based PDF page numbers')
    if len(set(pages)) != len(pages):
        raise ValueError(f'{doc["id"]} repeats a PDF page number')
    for number in pages:
        text = ' '.join((reader.pages[number - 1].extract_text() or '').split())
        if number == pages[0] and 'start' in doc:
            _, marker, tail = text.partition(doc['start'])
            if not marker:
                raise ValueError(f'{doc["id"]} start marker missing on PDF page {number}')
            text = marker + tail
        if number == pages[-1] and 'end' in doc:
            text, marker, _ = text.partition(doc['end'])
            if not marker:
                raise ValueError(f'{doc["id"]} end marker missing on PDF page {number}')
        if not text or not text.strip():
            raise ValueError(f'{doc["id"]} page {number} has no extractable text')
        yield number, text


def make_chunks(max_words=105, overlap=18, *, source_file=SOURCE_FILE, manifest_file=PDF_MANIFEST):
    if not 0 <= overlap < max_words:
        raise ValueError('overlap must be non-negative and smaller than chunk size')
    cards = json.loads(source_file.read_text(encoding='utf-8'))
    pdfs = json.loads(manifest_file.read_text(encoding='utf-8'))
    chunks, seen = [], set()
    for doc, pdf in [(card, False) for card in cards] + [(entry, True) for entry in pdfs]:
        validate_source(doc, pdf=pdf)
        if doc['id'] in seen:
            raise ValueError(f'Duplicate document ID: {doc["id"]}')
        seen.add(doc['id'])
        metadata = {key: value for key, value in doc.items() if key not in ('text', 'file', 'pages', 'start', 'end')}
        sections = pdf_pages(doc, (manifest_file.parent / 'pdfs').resolve()) if pdf else [(None, doc['text'])]
        for page, text in sections:
            words = text.split()
            if not words:
                raise ValueError(f'Empty evidence: {doc["id"]}')
            prefix = f'{doc["id"]}::p{page}' if page is not None else doc['id']
            for index, start in enumerate(range(0, len(words), max_words - overlap)):
                chunk = {**metadata, 'chunk_id': f'{prefix}::{index}', 'text': ' '.join(words[start:start + max_words])}
                if page is not None:
                    chunk['page'] = page
                    chunk['url'] = f'{doc["url"].split("#", 1)[0]}#page={page}'
                chunks.append(chunk)
                if start + max_words >= len(words):
                    break
    return chunks
