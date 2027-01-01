"""Run fictional cases through the actual local index and configured Ollama model."""
import csv
import json
from collections import Counter
from datetime import datetime, timezone
from time import perf_counter

from config import DATA_DIR, EMBED_MODEL, LLM_MODEL, ROOT
from src.rag_pipeline import CITATION, UniCare


def main():
    bot = UniCare()
    cases = json.loads((ROOT / 'tests' / 'test_queries.json').read_text(encoding='utf-8'))
    results = []
    for case in cases:
        for mode in ((False, True) if case.get('compare') else (True,)):
            expected_route = case['route'] if mode else case.get('baseline_route', case['route'])
            expected_source = case.get('source') if mode or 'baseline_route' not in case else case.get('baseline_source')
            row = {'id': case['id'], 'kind': case['kind'], 'query': case['query'],
                   'ontology_enabled': mode, 'expected_route': expected_route, 'expected_source': expected_source,
                   'human_review': 'unrated', 'error': None}
            start = perf_counter()
            try:
                reply = bot.answer(case['query'], ontology_enabled=mode)
                route = reply['route']
                source_ids = [source['id'] for source in reply['sources']]
                refs = [ref.casefold() for ref in CITATION.findall(reply['answer'])]
                route_ok = route == expected_route or (
                    expected_route == 'guidance' and route in {'generated_guidance', 'guidance_fallback'}
                )
                row.update(answer=reply['answer'], route=route, references=refs, sources=reply['sources'],
                           retrieved=reply['hits'], concepts=reply['concerns'], paths=reply['ontology_paths'],
                           route_ok=route_ok, source_ok=expected_source in [None, *source_ids],
                           citation_ids_ok=set(refs) <= set(source_ids))
            except Exception as exc:
                row['error'] = repr(exc)
            row['elapsed_seconds'] = round(perf_counter() - start, 3)
            results.append(row)
            print(case['id'], 'on' if mode else 'off', row.get('route', row['error']),
                  [hit['id'] for hit in row.get('retrieved', [])], flush=True)

    comparisons = []
    for case in (case for case in cases if case.get('compare')):
        baseline, enhanced = [row for row in results if row['id'] == case['id']]
        before = [h['id'] for h in baseline.get('retrieved', [])]
        after = [h['id'] for h in enhanced.get('retrieved', [])]
        comparisons.append({'id': case['id'], 'baseline_ids': before, 'enhanced_ids': after,
                            'baseline_route': baseline.get('route'), 'enhanced_route': enhanced.get('route'),
                            'baseline_sources': [item['id'] for item in baseline.get('sources', [])],
                            'enhanced_sources': [item['id'] for item in enhanced.get('sources', [])],
                            'ranking_changed': not (baseline['error'] or enhanced['error']) and before != after})
    report = {'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'ollama_model': LLM_MODEL,
              'embedding_model': EMBED_MODEL, 'unique_cases': len(cases), 'comparisons': comparisons, 'results': results}
    (DATA_DIR / 'evaluation_raw.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    columns = ('id', 'kind', 'ontology_enabled', 'route', 'expected_route', 'expected_source',
               'route_ok', 'source_ok', 'citation_ids_ok', 'elapsed_seconds', 'human_review', 'error')
    with (DATA_DIR / 'evaluation_summary.csv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(results)
    print('Routes:', dict(Counter(row.get('route', 'error') for row in results)))
    print('Ontology comparisons:', comparisons)
    failures = [row for row in results if not (row.get('route_ok') and row.get('source_ok') and row.get('citation_ids_ok'))]
    print(f'{len(results) - len(failures)}/{len(results)} automated checks passed. Human review is unrated.')
    return bool(failures)


if __name__ == '__main__':
    raise SystemExit(main())
