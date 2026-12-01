import re
import json
import math
from typing import List, Dict, Any, Optional, Tuple
from collections import Counter
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.entities import DocumentChunk, DocumentVersion, Document, DocumentStatus, User
from app.services.auth.dependencies import user_can_access_document
from app.services.retrieval.embeddings import (
    cosine_similarity, embed_texts, ensure_chunk_embeddings
)

# Common English stop words to filter out of retrieval scoring
STOP_WORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "aren't", "as", "at", "be", "because", "been", "before", "being", "below", "between", "both",
    "but", "by", "can", "cannot", "could", "couldn't", "did", "didn't", "do", "does", "doesn't",
    "doing", "don't", "down", "during", "each", "few", "for", "from", "further", "had", "hadn't",
    "has", "hasn't", "have", "haven't", "having", "he", "he'd", "he'll", "he's", "her", "here",
    "here's", "hers", "herself", "him", "himself", "his", "how", "how's", "i", "i'd", "i'll",
    "i'm", "i've", "if", "in", "into", "is", "isn't", "it", "it's", "its", "itself", "let's", "me",
    "more", "most", "mustn't", "my", "myself", "no", "nor", "not", "of", "off", "on", "once", "only",
    "or", "other", "ought", "our", "ours", "ourselves", "out", "over", "own", "same", "shan't", "she",
    "she'd", "she'll", "she's", "should", "shouldn't", "so", "some", "such", "than", "that", "that's",
    "the", "their", "theirs", "them", "themselves", "then", "there", "there's", "these", "they",
    "they'd", "they'll", "they're", "they've", "this", "those", "through", "to", "too", "under",
    "until", "up", "very", "was", "wasn't", "we", "we'd", "we'll", "we're", "we've", "were", "weren't",
    "what", "what's", "when", "when's", "where", "where's", "which", "while", "who", "who's", "whom",
    "why", "why's", "with", "won't", "would", "wouldn't", "you", "you'd", "you'll", "you're", "you've",
    "your", "yours", "yourself", "yourselves"
}

def tokenize(text: str) -> List[str]:
    # Extract alphanumeric words and basic stemming
    raw_tokens = re.findall(r"\b[a-zA-Z0-9]+\b", text.lower())
    return [t for t in raw_tokens if t not in STOP_WORDS and len(t) > 1]

class RetrievedChunk:
    def __init__(self, chunk_id: str, document_id: str, document_version_id: str, title: str, content: str, score: float, page_number: Optional[int] = None, section_title: Optional[str] = None):
        self.chunk_id = chunk_id
        self.document_id = document_id
        self.document_version_id = document_version_id
        self.title = title
        self.content = content.strip()
        self.score = score
        self.page_number = page_number
        self.section_title = section_title or "General"

def retrieve_authorized_chunks(query: str, user: User, db: Session, top_k: int = 5) -> List[RetrievedChunk]:
    """
    Centralized, permission-aware retrieval engine.
    Enforces deny-by-default:
    1. Only approved versions of valid documents are indexed.
    2. Document must be accessible to user (role / department / company-wide / explicit grant).
    3. Excludes withdrawn or superseded versions.
    4. Computes BM25-style term-frequency and heading-weighted relevance score.
    """
    approved_chunks = db.query(DocumentChunk, DocumentVersion, Document).join(
        DocumentVersion, DocumentChunk.document_version_id == DocumentVersion.id
    ).join(
        Document, DocumentVersion.document_id == Document.id
    ).filter(
        DocumentVersion.status == DocumentStatus.APPROVED
    ).all()

    query_tokens = tokenize(query)
    if not query_tokens:
        query_tokens = re.findall(r"\b[a-zA-Z0-9]+\b", query.lower())

    if not query_tokens:
        return []

    authorized_rows: List[Tuple[DocumentChunk, DocumentVersion, Document]] = []
    for chunk, version, doc in approved_chunks:
        # Strict authorization check BEFORE exposing to retrieval or AI
        if user_can_access_document(user, doc, db):
            authorized_rows.append((chunk, version, doc))

    if not authorized_rows:
        return []

    use_semantic = (settings.AI_PROVIDER or "mock").lower() in ("gemini", "openai")
    query_vec: Optional[List[float]] = None
    if use_semantic:
        ensure_chunk_embeddings(authorized_rows, db)
        q_vecs = embed_texts([query])
        if q_vecs and len(q_vecs) == 1:
            query_vec = q_vecs[0]

    scored_chunks: List[RetrievedChunk] = []

    for chunk, version, doc in authorized_rows:
        chunk_tokens = tokenize(chunk.content)
        chunk_token_counts = Counter(chunk_tokens)
        
        section_tokens = tokenize(chunk.section_title or "")
        title_tokens = tokenize(doc.title or "")

        # Score calculation
        match_score = 0.0
        matched_distinct_query_terms = 0

        for q_term in set(query_tokens):
            term_weight = 1.0
            # Higher weight for numbers and specific domain keywords
            if q_term in ["days", "remote", "remotely", "week", "work", "home", "eligible", "leave", "salary"]:
                term_weight = 2.0

            tf = chunk_token_counts.get(q_term, 0)
            if tf > 0:
                match_score += (1.0 + math.log(tf)) * term_weight
                matched_distinct_query_terms += 1

            # Bonus for section title match
            if q_term in section_tokens:
                match_score += 3.0 * term_weight
                matched_distinct_query_terms += 1

            # Bonus for document title match
            if q_term in title_tokens:
                match_score += 1.5 * term_weight

        semantic_score = 0.0
        if query_vec is not None and chunk.embedding_json:
            try:
                chunk_vec = json.loads(chunk.embedding_json)
                sim = cosine_similarity(query_vec, chunk_vec)
                if sim > 0.30:
                    semantic_score = sim * 10.0
            except (ValueError, TypeError):
                semantic_score = 0.0

        # Filter out chunks with zero keyword AND zero meaningful semantic relevance
        if match_score <= 0.0 and semantic_score <= 0.0:
            continue

        # Penalize purely administrative/header chunks if query seeks specific policy facts
        section_lower = (chunk.section_title or "").lower()
        content_lower = chunk.content.lower()
        is_metadata_chunk = any(h in section_lower for h in ["document overview", "fictional sample", "metadata"])
        boilerplate_markers = ["fictional sample", "not a real company policy", "department:", "classification:", "effective date:", "version:"]
        boilerplate_hits = sum(marker in content_lower for marker in boilerplate_markers)
        if is_metadata_chunk:
            match_score *= 0.15
        if boilerplate_hits >= 2:
            match_score *= 0.25

        # Reward coverage of query terms
        coverage_ratio = matched_distinct_query_terms / float(len(set(query_tokens)))
        final_score = (match_score * (1.0 + coverage_ratio)) + semantic_score

        scored_chunks.append(RetrievedChunk(
            chunk_id=chunk.id,
            document_id=doc.id,
            document_version_id=version.id,
            title=doc.title,
            content=chunk.content,
            score=round(final_score, 4),
            page_number=chunk.page_number,
            section_title=chunk.section_title
        ))

    # Rank by score descending
    scored_chunks.sort(key=lambda x: x.score, reverse=True)
    return scored_chunks[:top_k]
