import streamlit as st

from config import EMBED_MODEL, KDU, LLM_MODEL
from src.rag_pipeline import UniCare

st.set_page_config(page_title='UniCare AI | KDU Undergraduate Counselling Support', page_icon='🎓', layout='wide')
st.title('UniCare AI')
st.subheader('KDU Undergraduate Counselling Support')
st.caption(f'Preliminary information for {KDU} undergraduates. For professional care, speak with a qualified counsellor.')

with st.sidebar:
    st.caption(f'Local Ollama model: {LLM_MODEL}')
    st.caption(f'Embedding model: {EMBED_MODEL}')
    ontology_enabled = st.toggle('Use ontology-enhanced retrieval', value=True)
    diagnostics = st.toggle('Show technical diagnostics', value=False)
    if st.button('Clear conversation'):
        st.session_state.messages = []
        st.rerun()


@st.cache_resource(show_spinner='Loading local embeddings and index...')
def load_system():
    return UniCare()


def show_result(result):
    st.markdown(result['answer'])
    if result['sources']:
        with st.expander('Source references', expanded=True):
            for source in result['sources']:
                title, url = source['title'], source['url']
                label = f'[{title}]({url})' if url else title
                st.markdown(f'- {label} ({source["id"]})')
                st.caption(f'{source["section"]} · {source["publication"]} · {source["applicability"]}')
    if diagnostics:
        with st.expander('Retrieval and ontology'):
            st.write('Route', result['route'])
            st.write('Detected concepts', result['concerns'])
            st.write('Ontology relationships', result['ontology_paths'])
            for hit in result['hits']:
                st.markdown(f'**{hit["chunk_id"]}** | cosine={hit["similarity"]:.3f} | '
                            f'ontology bonus={hit["ontology_bonus"]:.2f} | score={hit["final_score"]:.3f}')
                st.caption(f'{hit["section"]} · {hit["applicability"]}')
                st.write(hit['text'])


try:
    bot = load_system()
except Exception as exc:
    st.error(f'Could not initialize local retrieval: {exc}')
    st.info('Run uv sync and launch with uv run streamlit run app.py. The first start downloads the embedding model.')
    st.stop()

if 'messages' not in st.session_state:
    st.session_state.messages = []
for message in st.session_state.messages:
    with st.chat_message(message['role']):
        if message['role'] == 'assistant':
            show_result(message['result'])
        else:
            st.write(message['text'])

question = st.chat_input('Ask about study, wellbeing, or KDU student support')
if question:
    with st.chat_message('user'):
        st.write(question)
    st.session_state.messages.append({'role': 'user', 'text': question})
    with st.chat_message('assistant'):
        try:
            result = bot.answer(question, ontology_enabled=ontology_enabled)
            show_result(result)
            st.session_state.messages.append({'role': 'assistant', 'result': result})
        except Exception as exc:
            st.error(f'Local inference error: {exc}')
            st.info(f'Check that Ollama is running and {LLM_MODEL} appears in ollama list.')
