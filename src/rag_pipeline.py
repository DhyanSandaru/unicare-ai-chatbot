"""Route sensitive questions and answer from locally retrieved evidence."""
import re

from src.llm_client import generate
from src.ontology_engine import OntologyEngine
from src.safety import crisis_response, is_crisis

POLICY_TOPICS = {'Attendance', 'Resit', 'Assessment', 'ExamProcedure', 'AcademicProgress'}
INSTITUTIONAL_TOPICS = POLICY_TOPICS | {'CounsellingAccess', 'CareerPlanning', 'ExamRecords', 'Mentoring', 'ReferralNeed'}
# Apply only when no concern keyword matched. Use raw cosine similarity, before reranking.
SEMANTIC_GUIDANCE_MIN_SIMILARITY = 0.22
CURRENT_DETAIL = re.compile(
    r'\b(?:fees?|costs?|price|hours?|24/7|booking link|book online|'
    r'phone|telephone|mobile number|contact number|email|e-mail|who is on duty)\b', re.I
)
OTHER_INSTITUTION = re.compile(r'\b(?:university of \w+|ecu sri lanka|sabaragamuwa university)\b', re.I)
DISTRESS = re.compile(r"(?:i )?(?:can['’]t cope(?: with it)?(?: anymore)?|feel overwhelmed|need help)[.! ]*", re.I)
CITATION = re.compile(r'\[(?:document_id:\s*)?([a-z][a-z0-9_]*)\]', re.I)
URL = re.compile(r'https?://[^\s)>]+', re.I)
INSTITUTIONAL_GENERATION = re.compile(
    r'\b(?:KDU|Kotelawala|(?:your|the) (?:university|faculty|department) '
    r'(?:offers|provides|requires|charges|guarantees|will))\b', re.I
)


def source_reference(hit):
    source = {key: hit[key] for key in ('id', 'title', 'url', 'scope', 'applicability', 'section', 'publication')}
    if 'page' in hit:
        source['page'] = hit.get('summary_page', hit['page'])
        source['url'] = f'{hit["url"].split("#", 1)[0]}#page={source["page"]}'
    if 'location' in hit:
        source['location'] = hit['location']
    return source


class UniCare:
    def __init__(self, retriever=None, ontology=None):
        self.ontology = ontology or OntologyEngine()
        if retriever is None:
            from src.retrieval import Retriever
            retriever = Retriever()
        self.retriever = retriever

    def answer(self, query, ontology_enabled=True, generator=generate):
        def result(answer, route, hits=(), sources=(), concerns=(), paths=()):
            return {'answer': answer, 'route': route, 'safety_route': route == 'crisis',
                    'hits': list(hits), 'sources': list(sources), 'concerns': list(concerns),
                    'ontology_paths': list(paths)}

        if is_crisis(query):
            return result(crisis_response(), 'crisis', sources=[{
                'id': 'national_helpline', 'title': 'National Mental Health Helpline',
                'url': 'https://nimh.health.gov.lk/en/1926-national-mental-health-helpline/',
                'scope': 'national', 'applicability': 'Sri Lanka national service',
                'section': 'Official helpline listing', 'publication': 'Official public listing',
            }], concerns=['CrisisRisk'], paths=['Deterministic safety route'])
        if OTHER_INSTITUTION.search(query):
            return result('I can help with KDU undergraduate resources and general student guidance. For another university’s services, use its official channels.', 'out_of_scope')
        if DISTRESS.fullmatch(query.strip()):
            return result('That sounds difficult. What is hardest right now: coursework, exams, settling in, or something else? If you feel unsafe, seek immediate help from someone nearby or local emergency services.', 'clarify')

        detected = self.ontology.detect_concerns(query)
        concerns = detected if ontology_enabled else []
        ids, paths = self.ontology.related_ids(concerns, query)
        hits = self.retriever.search(query, ontology_ids=ids)
        topics = set(detected) & INSTITUTIONAL_TOPICS
        relevant = [hit for hit in hits if hit['scope'] == 'kdu' and topics.intersection(hit.get('topics', []))]

        institutional_query = bool(topics) or 'kdu' in query.casefold() or 'kotelawala' in query.casefold()
        current_detail = CURRENT_DETAIL.search(query) or ('how much' in query.casefold() and not topics & POLICY_TOPICS)
        if institutional_query and current_detail:
            sources = [source_reference(hit) for hit in relevant[:1]]
            text = 'I cannot verify that current detail from the reviewed sources. Please check directly with the relevant KDU office or service.'
            return result(text, 'abstain', hits, sources, concerns, paths)

        if relevant:
            hit = relevant[0]
            source = source_reference(hit)
            # Reviewed summaries and source cards are the only text used for institutional claims.
            statement = hit['summary'] if 'summary' in hit else hit['text']
            text = f'{statement} [{hit["id"]}]\n\n**Applies to** {source["applicability"]}'
            return result(text, 'institutional_evidence', hits, [source], concerns, paths)
        if topics:
            text = ('I cannot verify the applicable KDU rule from these sources. '
                    'Check the handbook for your programme and intake or confirm the rule with your faculty.' if topics & POLICY_TOPICS else
                    'I could not find applicable KDU service information for that question. Please check with your faculty or specify which support you need.')
            return result(text, 'abstain', hits, concerns=concerns, paths=paths)
        guidance = [hit for hit in hits if hit['scope'] in {'general', 'synthetic'}]
        if not detected:
            guidance = [hit for hit in guidance if hit['similarity'] >= SEMANTIC_GUIDANCE_MIN_SIMILARITY]
        if not guidance and not detected:
            if institutional_query:
                return result('I could not find verified KDU information for that question. Please check with the relevant faculty or office.',
                              'abstain', hits, concerns=concerns, paths=paths)
            return result('I can help with study planning, exams, adjustment, wellbeing, and KDU student support. Which of these would you like help with?',
                          'clarify', hits, concerns=concerns, paths=paths)

        if guidance:
            guidance_ids = {hit['id'] for hit in guidance}
            guidance_paths = [path for path in paths if path.rsplit('[', 1)[-1].rstrip(']') in guidance_ids]
            answer = generator(query, guidance, concerns, guidance_paths).strip()
            citations = {match.group(1).casefold() for match in CITATION.finditer(answer)}
            if citations and citations <= guidance_ids and not URL.search(answer) and not INSTITUTIONAL_GENERATION.search(answer):
                answer = CITATION.sub(lambda match: f'[{match.group(1).casefold()}]', answer)
                used = [source_reference(hit) for hit in guidance if hit['id'] in citations]
                if any(source['scope'] == 'synthetic' for source in used):
                    answer = '**Includes an illustrative example**\n\n' + answer
                return result(answer, 'generated_guidance', hits, used, concerns, paths)
            # Use a reviewed general source when the model's attribution cannot be checked.
            hit = guidance[0]
            label = 'Illustrative example' if hit['scope'] == 'synthetic' else 'General guidance'
            return result(f'**{label}**\n\n{hit["text"]} [{hit["id"]}]', 'guidance_fallback', hits,
                          [source_reference(hit)], concerns, paths)
        return result('I could not find enough relevant guidance for that question.', 'abstain', hits, concerns=concerns, paths=paths)
