from unittest.mock import MagicMock, patch
from app.services.generation.provider import (
    GeminiProvider,
    OpenAIProvider,
    get_ai_provider,
    normalize_gemini_chat_model,
)
from app.services.retrieval.embeddings import normalize_gemini_embedding_model
from app.services.retrieval.engine import RetrievedChunk


def _sample_chunks():
    return [
        RetrievedChunk(
            chunk_id="chunk-1",
            document_id="doc-1",
            document_version_id="ver-1",
            title="Employee Handbook",
            content="Organization: Nexora Technologies Pvt. Ltd. Employees must report lost or stolen laptops to IT immediately.",
            score=9.5,
            page_number=1,
            section_title="Company Overview & Property",
        )
    ]


def test_deprecated_gemini_models_are_normalized():
    assert normalize_gemini_chat_model("gemini-2.5-flash") == "gemini-4-hydrogen"
    assert normalize_gemini_chat_model("gemini-2.0-flash") == "gemini-4-hydrogen"
    assert normalize_gemini_chat_model("gemini-4-hydrogen") == "gemini-4-hydrogen"
    assert normalize_gemini_embedding_model("text-embedding-004") == "gemini-embedding-001"
    assert normalize_gemini_embedding_model("gemini-embedding-001") == "gemini-embedding-001"


def test_gemini_provider_parses_structured_scenario_answer_and_retries_on_error():
    provider = GeminiProvider(api_key="test-key", model_name="gemini-2.5-flash")
    assert provider.model_name == "gemini-4-hydrogen"

    mock_interaction = MagicMock()
    mock_interaction.output_text = (
        '{"status": "answered", "answer": "Report lost or stolen laptops to IT immediately.", "cited_chunk_indices": [1]}'
    )

    mock_client = MagicMock()
    mock_client.interactions.create.side_effect = [
        RuntimeError("503 Service Unavailable"),
        mock_interaction,
    ]

    with patch("google.genai.Client", return_value=mock_client):
        result = provider.generate_answer("My laptop was stolen, what should I do?", _sample_chunks())

    assert result["status"] == "answered"
    assert "IT immediately" in result["answer"]
    assert result["cited_chunk_ids"] == ["chunk-1"]
    assert provider.model_name == "gemini-3.5-flash-lite"


def test_openai_provider_handles_insufficient_evidence():
    provider = OpenAIProvider(
        api_key="test-key",
        base_url="https://api.openai.com/v1",
        model_name="gpt-4o-mini",
    )

    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": '{"status": "insufficient_evidence", "answer": "Not found", "cited_chunk_indices": []}'
                }
            }
        ]
    }

    with patch("app.services.generation.provider.httpx.post", return_value=mock_resp):
        result = provider.generate_answer("What is the cafeteria menu?", _sample_chunks())

    assert result["status"] == "insufficient_evidence"
    assert result["cited_chunk_ids"] == []


def test_get_ai_provider_factory(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-gem")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "fake-oai")

    assert isinstance(get_ai_provider("gemini"), GeminiProvider)
    assert isinstance(get_ai_provider("openai"), OpenAIProvider)
    assert get_ai_provider("mock").model_name == "mock-chat-v1"
