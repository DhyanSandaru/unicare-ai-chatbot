"""Local FAISS semantic search and bounded ontology-aware reranking."""
import json

import numpy as np

from config import DATA_DIR, EMBED_MODEL, TOP_K
from src.ingestion import make_chunks, matches_audience

ONTOLOGY_BONUS = 0.15


class Retriever:
    def __init__(self, *, force_rebuild=False):
        import faiss
        from sentence_transformers import SentenceTransformer

        self.faiss = faiss
        self.model = SentenceTransformer(EMBED_MODEL)
        self.index_file = DATA_DIR / 'index.faiss'
        self.meta_file = DATA_DIR / 'chunks.json'
        DATA_DIR.mkdir(exist_ok=True)
        self.chunks = make_chunks()
        if not force_rebuild and self.index_file.exists() and self.meta_file.exists():
            saved = json.loads(self.meta_file.read_text(encoding='utf-8'))
            if saved == {'embedding_model': EMBED_MODEL, 'chunks': self.chunks}:
                self.index = faiss.read_index(str(self.index_file))
                dimension = getattr(self.model, 'get_embedding_dimension', None) or self.model.get_sentence_embedding_dimension
                if self.index.ntotal == len(self.chunks) and self.index.d == dimension():
                    return
        self.rebuild()

    def encode(self, texts):
        return np.ascontiguousarray(self.model.encode(texts, normalize_embeddings=True, convert_to_numpy=True), dtype='float32')

    def rebuild(self):
        if not self.chunks:
            raise ValueError('The knowledge base has no evidence to index.')
        vectors = self.encode([doc['text'] for doc in self.chunks])
        self.index = self.faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)
        self.faiss.write_index(self.index, str(self.index_file))
        metadata = {'embedding_model': EMBED_MODEL, 'chunks': self.chunks}
        self.meta_file.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def search(self, query, ontology_ids=(), k=TOP_K):
        # The small, exact index allows filtering scoped chunks before cutting the result list.
        scores, positions = self.index.search(self.encode([query]), self.index.ntotal)
        hits = []
        for score, pos in zip(scores[0], positions[0]):
            doc = self.chunks[int(pos)]
            if not matches_audience(query, doc.get('audience_terms', []), doc.get('programme_terms', []),
                                    intake_unverified=doc.get('intake_unverified', False)):
                continue
            bonus = ONTOLOGY_BONUS if doc['id'] in ontology_ids else 0
            hits.append({**doc, 'similarity': round(float(score), 4),
                         'ontology_bonus': bonus, 'final_score': round(float(score) + bonus, 4)})
        hits.sort(key=lambda hit: hit['final_score'], reverse=True)
        # Multiple pages of one PDF should leave room for other relevant documents.
        best_by_document = {}
        for hit in hits:
            best_by_document.setdefault(hit['id'], hit)
        return list(best_by_document.values())[:k]


if __name__ == '__main__':
    retriever = Retriever(force_rebuild=True)
    print(f'Indexed {retriever.index.ntotal} chunks with {EMBED_MODEL}.')
