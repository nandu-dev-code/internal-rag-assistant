import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.config import settings
from app.models.entities import (
    User, Conversation, Message, AnswerCitation, Feedback, DocumentChunk, FeedbackRating
)
from app.schemas.contracts import (
    QuestionRequest, QuestionResponse, CitationResponse,
    ConversationResponse, MessageResponse, FeedbackRequest
)
from app.services.auth.dependencies import get_current_user
from app.services.retrieval.engine import retrieve_authorized_chunks
from app.services.generation.provider import get_ai_provider, extract_supporting_excerpt

router = APIRouter(prefix="", tags=["Questions & Conversations"])

@router.post("/questions", response_model=QuestionResponse)
def ask_question(
    req: QuestionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    request_id = str(uuid.uuid4())

    # 1. Conversation resolution and ownership check
    if req.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == req.conversation_id,
            Conversation.user_id == user.id
        ).first()
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "CONVERSATION_NOT_FOUND", "message": "Conversation not found or access denied."}
            )
    else:
        # Create new conversation with title excerpt
        short_title = req.question[:40] + ("..." if len(req.question) > 40 else "")
        conversation = Conversation(
            user_id=user.id,
            title=short_title
        )
        db.add(conversation)
        db.flush()

    # 2. Persist user message
    user_msg = Message(
        conversation_id=conversation.id,
        role="user",
        content=req.question,
        request_id=request_id
    )
    db.add(user_msg)
    db.flush()

    # 3. Retrieve authorized chunks
    top_k = 6 if (settings.AI_PROVIDER or "mock").lower() != "mock" else 4
    chunks = retrieve_authorized_chunks(query=req.question, user=user, db=db, top_k=top_k)

    # 4. Generate answer using configured AI Provider
    ai_provider = get_ai_provider(settings.AI_PROVIDER)
    gen_result = ai_provider.generate_answer(question=req.question, context_chunks=chunks)

    # 5. Persist assistant message
    asst_msg = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=gen_result["answer"],
        status=gen_result["status"],
        request_id=request_id,
        prompt_version="v1.0",
        model_name=getattr(ai_provider, "model_name", settings.CHAT_MODEL)
    )
    db.add(asst_msg)
    db.flush()

    # 6. Build and verify citations
    citations_response: List[CitationResponse] = []
    chunk_map = {c.chunk_id: c for c in chunks}
    for chunk_id in gen_result.get("cited_chunk_ids", []):
        if chunk_id in chunk_map:
            c = chunk_map[chunk_id]
            citation_entity = AnswerCitation(
                message_id=asst_msg.id,
                document_chunk_id=c.chunk_id,
                document_id=c.document_id,
                document_version_id=c.document_version_id,
                title=c.title,
                page_number=c.page_number,
                section_title=c.section_title,
                supporting_text=extract_supporting_excerpt(req.question, c.content)
            )
            db.add(citation_entity)
            citations_response.append(CitationResponse(
                document_id=c.document_id,
                document_version_id=c.document_version_id,
                title=c.title,
                page_number=c.page_number,
                section_title=c.section_title,
                supporting_text=extract_supporting_excerpt(req.question, c.content)
            ))

    db.commit()

    return QuestionResponse(
        request_id=request_id,
        conversation_id=conversation.id,
        answer=gen_result["answer"],
        status=gen_result["status"],
        citations=citations_response
    )

@router.get("/conversations", response_model=List[ConversationResponse])
def get_user_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    convs = db.query(Conversation).filter(Conversation.user_id == user.id).order_by(Conversation.updated_at.desc()).all()
    results = []
    for c in convs:
        count = db.query(Message).filter(Message.conversation_id == c.id).count()
        results.append(ConversationResponse(
            id=c.id,
            title=c.title,
            created_at=c.created_at,
            updated_at=c.updated_at,
            message_count=count
        ))
    return results

@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageResponse])
def get_conversation_messages(
    conversation_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == user.id
    ).first()
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CONVERSATION_NOT_FOUND", "message": "Conversation not found or access denied."}
        )

    messages = db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.created_at.asc()).all()
    res = []
    for m in messages:
        citations = [
            CitationResponse(
                document_id=c.document_id,
                document_version_id=c.document_version_id,
                title=c.title,
                page_number=c.page_number,
                section_title=c.section_title,
                supporting_text=c.supporting_text
            ) for c in m.citations
        ]
        res.append(MessageResponse(
            id=m.id,
            role=m.role,
            content=m.content,
            status=m.status,
            created_at=m.created_at,
            citations=citations
        ))
    return res

@router.post("/messages/{message_id}/feedback")
def submit_feedback(
    message_id: str,
    req: FeedbackRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    msg = db.query(Message).join(Conversation).filter(
        Message.id == message_id,
        Conversation.user_id == user.id
    ).first()
    if not msg:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "MESSAGE_NOT_FOUND", "message": "Message not found or access denied."}
        )

    fb = Feedback(
        message_id=message_id,
        user_id=user.id,
        rating=req.rating,
        comment=req.comment
    )
    db.add(fb)
    db.commit()
    return {"status": "success", "message": "Feedback submitted successfully."}
