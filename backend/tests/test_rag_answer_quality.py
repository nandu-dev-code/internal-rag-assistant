from app.services.generation.provider import MockAIProvider, extract_supporting_excerpt
from app.services.retrieval.engine import RetrievedChunk


def chunk(chunk_id, content, score=1.0, section="General"):
    return RetrievedChunk(
        chunk_id=chunk_id,
        document_id="doc-1",
        document_version_id="version-1",
        title="Work From Home Policy",
        content=content,
        score=score,
        page_number=1,
        section_title=section,
    )


def test_mock_provider_answers_policy_question_from_supporting_sentence():
    metadata = chunk(
        "metadata",
        "[General] FICTIONAL SAMPLE — NOT A REAL COMPANY POLICY. Department: HR. "
        "Classification: Company-wide. Version: 1.0. Effective date: 1 October 2026. Purpose: Fictional sample policy.",
        9.0,
        "Document Body",
    )
    policy = chunk(
        "policy",
        "Eligible employees may work remotely up to 2 days per week with manager approval and subject to team coverage.",
        5.0,
        "Standard arrangement",
    )
    result = MockAIProvider().generate_answer(
        "How many days per week can eligible employees work remotely?", [metadata, policy]
    )
    assert result["status"] == "answered"
    assert "up to 2 days per week" in result["answer"]
    assert result["cited_chunk_ids"] == ["policy"]
    assert "FICTIONAL SAMPLE" not in result["answer"]


def test_absent_information_returns_insufficient_evidence():
    result = MockAIProvider().generate_answer(
        "Does the company reimburse internet expenses?",
        [chunk("wfh", "Eligible employees may work remotely up to 2 days per week with manager approval.")],
    )
    assert result["status"] == "insufficient_evidence"
    assert result["cited_chunk_ids"] == []


def test_citation_excerpt_selects_supporting_sentence_not_chunk_prefix():
    content = (
        "[General] FICTIONAL SAMPLE — NOT A REAL COMPANY POLICY. Department: HR. "
        "Version: 1.0. Effective date: 1 October 2026. "
        "Eligible employees may work remotely up to 2 days per week with manager approval."
    )
    excerpt = extract_supporting_excerpt("How many days per week can eligible employees work remotely?", content)
    assert "up to 2 days per week" in excerpt
    assert "FICTIONAL SAMPLE" not in excerpt
