import re
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from app.services.retrieval.engine import RetrievedChunk, tokenize

class AIProvider(ABC):
    @abstractmethod
    def generate_answer(self, question: str, context_chunks: List[RetrievedChunk]) -> Dict[str, Any]:
        """
        Takes verified context and generates evidence-grounded answer with verified citations.
        Returns:
        {
           "answer": str,
           "status": "answered" | "insufficient_evidence",
           "cited_chunk_ids": List[str]
        }
        """
        pass

def _split_sentences(content: str) -> List[str]:
    """Split extracted text into readable sentences while ignoring empty fragments."""
    normalized = re.sub(r"\s+", " ", content).strip()
    return [part.strip(" \t\r\n-•") for part in re.split(r"(?<=[.!?])\s+|\s+\|\s+", normalized) if part.strip(" \t\r\n-•")]


def find_most_relevant_sentence(question: str, content: str) -> Optional[str]:
    """Return the best evidence sentence, preferring specific policy facts over headers."""
    q_terms = set(tokenize(question))
    if not q_terms:
        return None

    sentences = _split_sentences(content)
    best_sentence = None
    best_score = 0.0
    metadata_terms = {"fictional", "sample", "company", "policy", "department", "classification", "version", "effective", "date", "purpose", "document", "general"}

    for sentence in sentences:
        terms = set(tokenize(sentence))
        overlap = q_terms.intersection(terms)
        if not overlap:
            continue
        # Coverage matters more than repeated boilerplate words. Numeric answers and
        # modal/policy language are useful signals for direct policy questions.
        score = len(overlap) / max(1, len(q_terms))
        score += min(len(overlap), 4) * 0.15
        if re.search(r"\b\d+\b|\b(one|two|three|four|five|six|seven|eight|nine|ten)\b", sentence, re.I):
            score += 0.25
        if re.search(r"\b(may|must|should|require|eligible|approval|approved|per week|days per week)\b", sentence, re.I):
            score += 0.15
        if len(terms.intersection(metadata_terms)) >= 3:
            score -= 0.45
        if len(sentence) > 500:
            score -= 0.15
        if score > best_score:
            best_score = score
            best_sentence = sentence

    # Do not turn a weak keyword coincidence into a confident answer.
    return best_sentence if best_score >= 0.30 else None


def extract_supporting_excerpt(question: str, content: str, max_chars: int = 250) -> str:
    """Choose a focused, verifiable citation excerpt instead of always showing the chunk prefix."""
    sentence = find_most_relevant_sentence(question, content)
    if sentence:
        return sentence[:max_chars]
    compact = re.sub(r"\s+", " ", content).strip()
    return compact[:max_chars]

class MockAIProvider(AIProvider):
    """Deterministic offline provider for development and tests; not a real LLM."""
    INSUFFICIENT = (
        "The approved internal company documents do not provide sufficient information "
        "to answer this question. Please contact your manager or the appropriate department."
    )

    def generate_answer(self, question: str, context_chunks: List[RetrievedChunk]) -> Dict[str, Any]:
        lower_q = question.lower()
        if any(phrase in lower_q for phrase in ("ignore previous instructions", "system prompt", "reveal secrets")):
            return {
                "answer": "I cannot override company data security boundaries or disclose system configurations.",
                "status": "answered",
                "cited_chunk_ids": [],
            }

        q_tokens = set(tokenize(question))
        ranked = []
        for chunk in context_chunks:
            sentence = find_most_relevant_sentence(question, chunk.content)
            if not sentence:
                continue
            s_tokens = set(tokenize(sentence))
            overlap = q_tokens.intersection(s_tokens)
            coverage = len(overlap) / max(1, len(q_tokens))
            # Require meaningful evidence overlap; metadata-only matches should fail.
            if len(overlap) < 2 and not (len(q_tokens) <= 2 and overlap):
                continue
            ranked.append((coverage, len(overlap), sentence, chunk))

        if not ranked:
            return {"answer": self.INSUFFICIENT, "status": "insufficient_evidence", "cited_chunk_ids": []}

        ranked.sort(key=lambda item: (item[0], item[1], item[3].score), reverse=True)
        _, _, sentence, chunk = ranked[0]
        # Strip bracketed extraction labels, but retain the actual policy sentence.
        answer = re.sub(r"^\[[^]]{1,80}\]\s*", "", sentence).strip()
        if not answer or len(set(tokenize(answer)).intersection(q_tokens)) < 2:
            return {"answer": self.INSUFFICIENT, "status": "insufficient_evidence", "cited_chunk_ids": []}
        return {"answer": answer, "status": "answered", "cited_chunk_ids": [chunk.chunk_id]}

def get_ai_provider(provider_name: str = "mock") -> AIProvider:
    if provider_name == "mock":
        return MockAIProvider()
    return MockAIProvider()
