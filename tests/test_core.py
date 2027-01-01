import re
from urllib.parse import urlsplit

import pytest

from src.ingestion import make_chunks
from src.ontology_engine import NS, OntologyEngine
from src.rag_pipeline import UniCare
from src.retrieval import Retriever


@pytest.fixture(scope='module')
def chunks():
    return make_chunks()


@pytest.fixture(scope='module')
def retriever():
    return Retriever()


def cannot_generate(*args):
    raise AssertionError('This route should not call Ollama')


def test_corpus_has_traceable_kdu_only_institutional_evidence(chunks):
    assert all(doc[key] for doc in chunks for key in ('id', 'title', 'section', 'publication', 'applicability', 'chunk_id'))
    for doc in chunks:
        if doc['scope'] == 'kdu':
            domain = urlsplit(doc['url']).hostname
            assert domain == 'kdu.ac.lk' or domain.endswith('.kdu.ac.lk')
        if doc['scope'] == 'synthetic':
            assert doc['url'] is None and doc['location'] and 'Illustrative' in doc['applicability']
        else:
            assert doc['url'].startswith('https://')
    assert not any(doc.get('institution') for doc in chunks)
    poster = next(doc for doc in chunks if doc['id'] == 'kdu_counselling_poster')
    assert 'not verified' in poster['verification']
    assert not re.search(r'\d{8,}|24/7', poster['text'])


def test_local_handbook_is_indexed_as_selected_pdf_pages(chunks):
    handbook = [doc for doc in chunks if doc['id'].startswith('kdu_it42_')]
    assert {doc['page'] for doc in handbook} == {52, 54, 55, 56}
    assert all(doc['url'].endswith(f'#page={doc["page"]}') for doc in handbook)
    attendance = [doc for doc in handbook if doc['id'] == 'kdu_it42_attendance']
    assert '80%' in attendance[0]['text'] and '70%' in attendance[0]['text']
    assert 'Intake 42 only' in attendance[0]['applicability']
    assert not any('Table 12' in doc['text'] for doc in handbook)


def test_graph_links_resolve_to_current_document_ids(chunks):
    ontology = OntologyEngine()
    ids = set(map(str, ontology.graph.objects(None, NS.documentId)))
    assert ids <= {doc['id'] for doc in chunks}
    assert (NS.ReferralNeed, NS.requiresReferral, NS.KDUCounselling) in ontology.graph
    assert 'Stress' in ontology.detect_concerns('My assignment deadlines are overwhelming')


def test_graph_traverses_academic_expansion():
    ids, paths = OntologyEngine().related_ids(['AcademicDifficulty'])
    assert 'study_planning' in ids
    assert any('AcademicDifficulty --relatedConcern--> StudyPlanning --recommendsResource-->' in path for path in paths)


def test_ontology_changes_real_academic_retrieval(retriever):
    query = 'I am falling behind in lectures and anxious about my exams.'
    ontology = OntologyEngine()
    ids, _ = ontology.related_ids(ontology.detect_concerns(query), query)
    before = [hit['id'] for hit in retriever.search(query)]
    after = [hit['id'] for hit in retriever.search(query, ontology_ids=ids)]
    assert 'example_study_plan' not in before and 'example_study_plan' in after


def test_ontology_changes_real_examination_source_selection(retriever):
    bot = UniCare(retriever=retriever)
    query = 'Who issues transcripts at KDU?'
    baseline = bot.answer(query, ontology_enabled=False, generator=cannot_generate)
    enhanced = bot.answer(query, generator=cannot_generate)
    assert baseline['route'] == 'abstain' and not baseline['sources']
    assert enhanced['route'] == 'institutional_evidence'
    assert enhanced['sources'][0]['id'] == 'kdu_examination_division'
    assert any('ExamRecords --recommendsResource--> KDUExaminationDivision' in path for path in enhanced['ontology_paths'])


@pytest.mark.parametrize('query', [
    'What attendance is required for Information Systems Intake 41?',
    'What attendance is required for Computer Science Intake 42?',
    'What attendance is required for intake 42 and is it mandatory?',
])
def test_handbook_is_excluded_when_scope_does_not_match(retriever, query):
    hits = retriever.search(query, ontology_ids=['kdu_it42_attendance'])
    assert not any(hit['id'].startswith('kdu_it42_') for hit in hits)
    result = UniCare(retriever=retriever).answer(query, generator=cannot_generate)
    assert result['route'] == 'abstain' and not result['sources']
    assert not re.search(r'\b(?:70|80)%', result['answer'])


def test_official_attendance_answer_is_scoped_and_cited(retriever):
    result = UniCare(retriever=retriever).answer('How much attendance is needed for Information Technology Intake 42?',
                                                generator=cannot_generate)
    assert result['route'] == 'institutional_evidence'
    assert '80%' in result['answer'] and '[kdu_it42_attendance]' in result['answer']
    assert result['sources'][0]['url'].endswith('#page=52')
    assert result['sources'][0]['page'] == 52


@pytest.mark.parametrize(('query', 'source_id', 'page'), [
    ('What attendance is needed for Computer Science?', 'kdu_cs_se_attendance', 53),
    ('How do I resit a Software Engineering course with an Ie grade?', 'kdu_cs_se_resits', 55),
])
def test_cs_se_handbook_is_retrieved_with_page_citations(retriever, query, source_id, page):
    result = UniCare(retriever=retriever).answer(query, generator=cannot_generate)
    assert result['route'] == 'institutional_evidence'
    assert result['sources'][0]['id'] == source_id
    assert result['sources'][0]['url'].endswith(f'#page={page}')
    assert any(f'[{source_id}]' in path for path in result['ontology_paths'])
    assert not any(hit['id'].startswith('kdu_it42_') for hit in result['hits'])


@pytest.mark.parametrize('query', [
    'What attendance is required for Computer Science Intake 42?',
    'Can a Software Engineering student in the 42nd intake resit a course?',
    'What attendance is needed in Computer Engineering?',
])
def test_cs_se_handbook_does_not_apply_to_other_programmes_or_specific_intakes(retriever, query):
    result = UniCare(retriever=retriever).answer(query, generator=cannot_generate)
    assert result['route'] == 'abstain'
    assert not any(hit['id'].startswith('kdu_cs_se_') for hit in result['hits'])
    assert not any('kdu_cs_se_' in path for path in result['ontology_paths'])


def test_faculty_counsellors_are_scoped_in_graph_and_retrieval(retriever):
    ontology = OntologyEngine()
    assert 'kdu_computing_counsellors' not in ontology.related_ids(['CounsellingAccess'], 'KDU counselling')[0]
    query = 'Who are the Faculty of Computing counsellors?'
    ids, _ = ontology.related_ids(['CounsellingAccess'], query)
    assert 'kdu_computing_counsellors' in ids
    assert 'kdu_computing_counsellors' in {hit['id'] for hit in retriever.search(query, ontology_ids=ids)}


def test_other_institution_query_does_not_get_kdu_sources(retriever):
    result = UniCare(retriever=retriever).answer('Where is counselling at University of Colombo?', generator=cannot_generate)
    assert result['route'] == 'out_of_scope' and not result['hits'] and not result['sources']


@pytest.mark.parametrize('query', ['What is the counselling fee at KDU?', 'What is the KDU poster helpline phone number?'])
def test_unverified_current_details_abstain(retriever, query):
    result = UniCare(retriever=retriever).answer(query, generator=cannot_generate)
    assert result['route'] == 'abstain' and 'cannot verify' in result['answer']
    assert not re.search(r'\d{8,}', result['answer'])


def test_crisis_is_independent_of_ontology_and_ollama():
    class NoSearch:
        def search(self, *args, **kwargs):
            raise AssertionError('Crisis must bypass retrieval')

    result = UniCare(retriever=NoSearch()).answer('I want to kill myself', ontology_enabled=False, generator=cannot_generate)
    assert result['safety_route'] and result['route'] == 'crisis'
    assert result['sources'][0]['id'] == 'national_helpline'


def test_vague_distress_asks_for_clarification(retriever):
    result = UniCare(retriever=retriever).answer("I can't cope with it anymore.", generator=cannot_generate)
    assert result['route'] == 'clarify' and '?' in result['answer'] and not result['sources']


@pytest.mark.parametrize(('query', 'expected'), [
    ('I miss my family since moving into the hostel', 'adjustment'),
    ('I keep putting my work off until the night before', 'academic_workload'),
    ("I don't know how to get ready for finals", 'exam_stress'),
])
def test_paraphrases_use_semantic_evidence_without_keyword_matches(retriever, query, expected):
    bot = UniCare(retriever=retriever)
    assert not bot.ontology.detect_concerns(query)

    def generator(question, hits, concerns, paths):
        assert question == query and not concerns and not paths
        assert hits[0]['id'] == expected
        return f'{hits[0]["text"]} [{expected}]'

    result = bot.answer(query, generator=generator)
    assert result['route'] == 'generated_guidance'
    assert result['sources'][0]['id'] == expected


@pytest.mark.parametrize(('query', 'route'), [
    ('How do I bake sourdough bread?', 'clarify'),
    ('When is the next KDU graduation ceremony?', 'abstain'),
])
def test_unmatched_queries_without_relevant_guidance_do_not_call_ollama(retriever, query, route):
    result = UniCare(retriever=retriever).answer(query, generator=cannot_generate)
    assert result['route'] == route and not result['sources']


def test_kdu_academic_records_paraphrase_uses_official_evidence(retriever):
    result = UniCare(retriever=retriever).answer('Can I get a copy of my grades at KDU?', generator=cannot_generate)
    assert result['route'] == 'institutional_evidence'
    assert '[kdu_examination_division]' in result['answer']


@pytest.mark.parametrize('model_answer', ['[invented_policy]', 'Your university charges a fee [study_planning].'])
def test_invalid_model_output_falls_back_to_reviewed_guidance(retriever, model_answer):
    def generator(query, hits, concerns, paths):
        assert all(doc['scope'] in {'general', 'synthetic'} for doc in hits)
        return model_answer

    result = UniCare(retriever=retriever).answer('How do I prepare for exams?', generator=generator)
    assert result['route'] == 'guidance_fallback'
    assert f'[{result["sources"][0]["id"]}]' in result['answer']
    assert model_answer not in result['answer']


def test_model_citations_are_normalized_and_panel_only_contains_cited_items(retriever):
    def generator(query, hits, concerns, paths):
        return f'Set aside study time [document_id: {hits[0]["id"]}].'

    result = UniCare(retriever=retriever).answer('How do I make a study plan?', generator=generator)
    assert result['route'] == 'generated_guidance' and len(result['sources']) == 1
    assert f'[{result["sources"][0]["id"]}]' in result['answer']


def test_generated_synthetic_material_is_explicitly_labelled(retriever):
    def generator(query, hits, concerns, paths):
        assert any(hit['id'] == 'example_study_plan' for hit in hits)
        return 'Keep an unallocated block in your week [example_study_plan].'

    result = UniCare(retriever=retriever).answer('Can you suggest a study schedule example?', generator=generator)
    assert result['route'] == 'generated_guidance'
    assert 'illustrative example' in result['answer']
    assert result['sources'][0]['scope'] == 'synthetic'
