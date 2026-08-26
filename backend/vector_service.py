import json
import math
import numpy as np
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from backend.models import EmbeddingRecord, Report, FeedbackLog

class VectorPrecedentService:
    def __init__(self):
        self.dimension = 384
        self.model_name = "all-MiniLM-L6-v2"
        self._encoder = None

    def _get_encoder(self):
        """Lazy load lightweight encoder or deterministic hashing representation."""
        if self._encoder is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._encoder = SentenceTransformer("all-MiniLM-L6-v2")
            except Exception:
                self._encoder = "hash_fallback"
        return self._encoder

    def generate_embedding(self, text: str) -> List[float]:
        """Generates a 384-dimensional normalized vector for incident text."""
        enc = self._get_encoder()
        if enc != "hash_fallback":
            vec = enc.encode(text, convert_to_numpy=True)
            norm = np.linalg.norm(vec)
            if norm > 0:
                vec = vec / norm
            return vec.tolist()
        else:
            # Deterministic character-ngram feature hashing fallback (384 dim)
            vec = np.zeros(self.dimension, dtype=np.float32)
            words = text.lower().split()
            for word in words:
                h = abs(hash(word)) % self.dimension
                vec[h] += 1.0
            for i in range(len(text) - 3):
                gram = text[i:i+4].lower()
                h = abs(hash(gram)) % self.dimension
                vec[h] += 0.5
            norm = np.linalg.norm(vec)
            if norm > 0:
                vec = vec / norm
            return vec.tolist()

    @staticmethod
    def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
        a = np.array(vec_a, dtype=np.float32)
        b = np.array(vec_b, dtype=np.float32)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return float(np.dot(a, b) / (norm_a * norm_b))

    async def find_precedents(
        self,
        db: AsyncSession,
        query_text: str,
        top_k: int = 3,
        threshold: float = 0.65
    ) -> List[Dict[str, Any]]:
        """
        Retrieves top approved human feedback precedents above similarity threshold.
        Returns empty list during cold start.
        """
        query_vec = self.generate_embedding(query_text)
        
        # Query only approved feedback records with embeddings
        query = select(EmbeddingRecord).where(EmbeddingRecord.feedback_status == "approved")
        result = await db.execute(query)
        records = result.scalars().all()

        if not records:
            return []

        scored_precedents = []
        for rec in records:
            try:
                rec_vec = json.loads(rec.embedding_json)
                sim = self.cosine_similarity(query_vec, rec_vec)
                if sim >= threshold:
                    # Fetch linked report text snippet
                    rep_res = await db.execute(select(Report).where(Report.id == rec.report_id))
                    rep = rep_res.scalar_one_or_none()
                    snippet = rep.raw_text[:150] + "..." if rep else "Report details"

                    scored_precedents.append({
                        "report_id": rec.report_id,
                        "similarity": round(sim, 3),
                        "corrected_classification": rec.corrected_classification,
                        "source_type": rec.source_type,
                        "reviewer_id": rec.reviewer_id,
                        "snippet": snippet
                    })
            except Exception:
                continue

        scored_precedents.sort(key=lambda x: x["similarity"], reverse=True)
        return scored_precedents[:top_k]

# Global singleton
vector_service = VectorPrecedentService()
