import os
import json
import re
from typing import Dict, List, Tuple, Any

class JargonNormalizer:
    def __init__(self, jargon_map_path: str = None):
        if jargon_map_path is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            jargon_map_path = os.path.join(base_dir, "jargon_map.json")
        
        self.jargon_map: Dict[str, Dict[str, Any]] = {}
        if os.path.exists(jargon_map_path):
            with open(jargon_map_path, "r", encoding="utf-8") as f:
                self.jargon_map = json.load(f)
        else:
            self.jargon_map = {}

    def normalize(self, text: str) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Preserves the original report while producing an enriched/normalized text for NLP processing.
        Records detected jargon terms with their definitions.
        Never alters the original text or evidence substring integrity.
        """
        if not text:
            return "", []

        detected_terms: List[Dict[str, Any]] = []
        normalized_text = text

        # Sort terms by descending length to match longest multi-word phrases first
        sorted_terms = sorted(self.jargon_map.keys(), key=len, reverse=True)

        for term in sorted_terms:
            # Match word boundary case-insensitively
            pattern = re.compile(rf'\b{re.escape(term)}\b', re.IGNORECASE)
            matches = list(pattern.finditer(text))
            
            if matches:
                info = self.jargon_map[term]
                detected_terms.append({
                    "term": term,
                    "matched_count": len(matches),
                    "normalized": info.get("normalized", term),
                    "category": info.get("category", "General"),
                    "definition": info.get("definition", ""),
                    "sif_relevance": info.get("sif_relevance", "Medium")
                })
                # In normalized text, provide context annotation in brackets if helpful,
                # while keeping raw text completely intact in callers.
                # Here we replace in normalized_text:
                replacement = f"{term} ({info.get('normalized', term)})"
                # Only replace first occurrence in normalized_text to avoid bloat
                normalized_text = pattern.sub(replacement, normalized_text, count=1)

        return normalized_text, detected_terms

# Global singleton instance
normalizer = JargonNormalizer()
