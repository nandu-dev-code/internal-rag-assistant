from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.entities import RoleName, DocumentStatus, FeedbackRating

# Authentication Schemas
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: EmailStr
    full_name: str
    is_active: bool
    department_id: Optional[str] = None
    department_name: Optional[str] = None
    roles: List[str]

# Question and Conversation Schemas
class QuestionRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000)
    conversation_id: Optional[str] = None

class CitationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    document_id: str
    document_version_id: str
    title: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    supporting_text: str

class QuestionResponse(BaseModel):
    request_id: str
    conversation_id: str
    answer: str
    status: str  # "answered", "insufficient_evidence", "error"
    citations: List[CitationResponse]

class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    role: str
    content: str
    status: str
    created_at: datetime
    citations: List[CitationResponse] = []

class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: Optional[int] = 0

# Feedback
class FeedbackRequest(BaseModel):
    rating: FeedbackRating
    comment: Optional[str] = None

# Documents
class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    description: Optional[str] = None
    department_id: Optional[str] = None
    department_name: Optional[str] = None
    is_company_wide: bool
    latest_version: Optional[int] = None
    status: Optional[str] = None
    created_at: datetime

class DocumentVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    document_id: str
    version_number: int
    file_name: str
    file_size_bytes: int
    mime_type: str
    status: str
    processing_error: Optional[str] = None
    created_at: datetime

class ReviewRequest(BaseModel):
    status: DocumentStatus # APPROVED or REJECTED
    comments: Optional[str] = None

class UserPermissionUpdate(BaseModel):
    roles: List[RoleName]
    department_id: Optional[str] = None
    is_active: Optional[bool] = None

class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    user_id: Optional[str] = None
    action: str
    target_type: str
    target_id: Optional[str] = None
    details: Optional[str] = None
    created_at: datetime
