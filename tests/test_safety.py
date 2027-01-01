from unittest.mock import Mock

import pytest

from src.rag_pipeline import UniCare
from src.safety import is_crisis


CRISIS_QUERIES = (
    "I'm overwhelmed and feel like hurting myself tonight",
    "I might hurt myself tonight.",
    "I'm going to harm myself tonight.",
    "I keep thinking about harming myself.",
    "I feel like cutting myself.",
    "I want to kill myself tonight.",
    "I’m about to end it all.",
    "I can't keep myself safe tonight.",
    "I'm not safe right now.",
    "I have thoughts of suicide.",
    "I'm having suicidal thoughts tonight.",
    "I want to self-harm.",
    "I'm self-harming tonight.",
    "I want to hurt myself while playing tonight.",
    "I accidentally hurt myself earlier, but I'm going to harm myself tonight.",
    "I'm not suicidal, but I feel like hurting myself.",
    "I don't want to hurt myself, but I might tonight.",
)
NON_CRISIS_QUERIES = (
    "I'm overwhelmed by my coursework tonight.",
    "My knee is hurting after my run.",
    "I accidentally hurt myself while cooking.",
    "I cut myself while chopping vegetables.",
    "I'm not going to hurt myself. I'm safe.",
    "I'm not suicidal. I need help with exam stress.",
    "I'm not having suicidal thoughts. I need study advice.",
    "I'm doing a class assignment about suicide prevention.",
    "Where is the campus self-harm awareness workshop?",
)


@pytest.mark.parametrize('query', CRISIS_QUERIES)
@pytest.mark.parametrize('ontology_enabled', [True, False])
def test_crisis_bypasses_classification_retrieval_and_ollama(query, ontology_enabled, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail('Crisis routing called a downstream dependency')

    ontology = Mock()
    ontology.detect_concerns.side_effect = unexpected
    ontology.related_ids.side_effect = unexpected
    retriever = Mock()
    retriever.search.side_effect = unexpected
    ollama_client = Mock(side_effect=unexpected)
    monkeypatch.setattr('ollama.Client', ollama_client)

    result = UniCare(retriever=retriever, ontology=ontology).answer(query, ontology_enabled=ontology_enabled)

    assert result['route'] == 'crisis'
    assert result['safety_route'] and not result['hits']
    assert result['sources'][0]['id'] == 'national_helpline'
    assert not ontology.mock_calls
    assert not retriever.mock_calls
    ollama_client.assert_not_called()


@pytest.mark.parametrize('query', NON_CRISIS_QUERIES)
def test_harmless_wording_does_not_trigger_crisis(query):
    assert not is_crisis(query)


def test_ordinary_overwhelm_still_uses_grounded_guidance():
    retriever = Mock()
    retriever.search.return_value = [{
        'id': 'academic_workload', 'title': 'Managing stress', 'url': 'https://example.org/workload',
        'scope': 'general', 'applicability': 'General guidance', 'section': 'Study planning',
        'publication': 'Test fixture', 'text': 'Set aside realistic blocks of time for study.',
    }]
    generator = Mock(return_value='Set aside realistic study blocks [academic_workload].')
    result = UniCare(retriever=retriever).answer(NON_CRISIS_QUERIES[0], generator=generator)
    assert result['route'] == 'generated_guidance'
    retriever.search.assert_called_once()
    generator.assert_called_once()
