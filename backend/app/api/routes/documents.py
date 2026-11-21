import os
import shutil
import uuid
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.config import settings
from app.models.entities import (
    User, Document, DocumentVersion, DocumentReview, DocumentChunk,
    DocumentStatus, RoleName, AuditLog
)
from app.schemas.contracts import (
    DocumentResponse, DocumentVersionResponse, ReviewRequest
)
from app.services.auth.dependencies import (
    get_current_user, RoleChecker, get_user_role_names, user_can_access_document
)
from app.services.documents.processor import (
    compute_sha256, extract_text_from_file, chunk_text, SUPPORTED_MIME_TYPES
)

router = APIRouter(prefix="", tags=["Documents & Reviews"])

os.makedirs(settings.STORAGE_DIR, exist_ok=True)

@router.post("/documents", response_model=DocumentResponse, status_code=status.HTTP_202_ACCEPTED)
def upload_new_document(
    title: str = Form(...),
    description: Optional[str] = Form(None),
    department_id: Optional[str] = Form(None),
    is_company_wide: bool = Form(False),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Verify manager, admin, or uploader permission
    roles = get_user_role_names(user, db)
    if RoleName.ADMIN.value not in roles and RoleName.DEPARTMENT_MANAGER.value not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Only department managers and administrators may upload documents."}
        )

    # Validate file type
    if file.content_type not in SUPPORTED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "UNSUPPORTED_FILE_TYPE", "message": f"Unsupported file type: {file.content_type}"}
        )

    # Create document record
    doc = Document(
        title=title,
        description=description,
        department_id=department_id or user.department_id,
        is_company_wide=is_company_wide,
        created_by_user_id=user.id
    )
    db.add(doc)
    db.flush()

    # Save physical file
    safe_filename = f"{doc.id}_v1_{file.filename}"
    file_path = os.path.join(settings.STORAGE_DIR, safe_filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file_size = os.path.getsize(file_path)
    if file_size > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={"code": "FILE_TOO_LARGE", "message": f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB}MB"}
        )

    checksum = compute_sha256(file_path)

    # Create version 1 record
    version = DocumentVersion(
        document_id=doc.id,
        version_number=1,
        file_name=file.filename,
        file_path=file_path,
        file_size_bytes=file_size,
        file_checksum_sha256=checksum,
        mime_type=file.content_type,
        status=DocumentStatus.PROCESSING,
        created_by_user_id=user.id
    )
    db.add(version)
    db.flush()

    # Process extraction & chunking synchronously or as safe task
    try:
        sections = extract_text_from_file(file_path, file.content_type)
        chunks_data = chunk_text(sections)
        for c in chunks_data:
            chunk = DocumentChunk(
                document_version_id=version.id,
                chunk_index=c["chunk_index"],
                content=c["content"],
                page_number=c["page_number"],
                section_title=c["section_title"]
            )
            db.add(chunk)
        version.status = DocumentStatus.PENDING_REVIEW
    except Exception as e:
        version.status = DocumentStatus.FAILED
        version.processing_error = str(e)

    # Audit log
    audit = AuditLog(
        user_id=user.id,
        action="DOCUMENT_UPLOAD",
        target_type="document",
        target_id=doc.id,
        details=json.dumps({"version": 1, "filename": file.filename})
    )
    db.add(audit)
    db.commit()
    db.refresh(doc)

    return DocumentResponse(
        id=doc.id,
        title=doc.title,
        description=doc.description,
        department_id=doc.department_id,
        department_name=doc.department.name if doc.department else None,
        is_company_wide=doc.is_company_wide,
        latest_version=1,
        status=version.status.value,
        created_at=doc.created_at
    )

@router.get("/documents", response_model=List[DocumentResponse])
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List documents authorized for the current user"""
    all_docs = db.query(Document).order_by(Document.created_at.desc()).all()
    accessible = []
    for doc in all_docs:
        if user_can_access_document(user, doc, db):
            latest_v = db.query(DocumentVersion).filter(DocumentVersion.document_id == doc.id).order_by(DocumentVersion.version_number.desc()).first()
            accessible.append(DocumentResponse(
                id=doc.id,
                title=doc.title,
                description=doc.description,
                department_id=doc.department_id,
                department_name=doc.department.name if doc.department else None,
                is_company_wide=doc.is_company_wide,
                latest_version=latest_v.version_number if latest_v else None,
                status=latest_v.status.value if latest_v else None,
                created_at=doc.created_at
            ))
    return accessible

@router.get("/documents/{document_id}", response_model=DocumentResponse)
def get_document(document_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc or not user_can_access_document(user, doc, db):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DOCUMENT_NOT_FOUND", "message": "Document not found or access denied."}
        )

    latest_v = db.query(DocumentVersion).filter(DocumentVersion.document_id == doc.id).order_by(DocumentVersion.version_number.desc()).first()
    return DocumentResponse(
        id=doc.id,
        title=doc.title,
        description=doc.description,
        department_id=doc.department_id,
        department_name=doc.department.name if doc.department else None,
        is_company_wide=doc.is_company_wide,
        latest_version=latest_v.version_number if latest_v else None,
        status=latest_v.status.value if latest_v else None,
        created_at=doc.created_at
    )

@router.get("/documents/{document_id}/download")
def download_document(document_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc or not user_can_access_document(user, doc, db):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DOCUMENT_NOT_FOUND", "message": "Document not found or access denied."}
        )
    latest_v = db.query(DocumentVersion).filter(
        DocumentVersion.document_id == doc.id,
        DocumentVersion.status == DocumentStatus.APPROVED
    ).order_by(DocumentVersion.version_number.desc()).first()

    if not latest_v:
        # Fallback to latest version for review if user has reviewer/manager role
        roles = get_user_role_names(user, db)
        if RoleName.ADMIN.value in roles or RoleName.REVIEWER.value in roles or RoleName.DEPARTMENT_MANAGER.value in roles:
            latest_v = db.query(DocumentVersion).filter(DocumentVersion.document_id == doc.id).order_by(DocumentVersion.version_number.desc()).first()

    if not latest_v or not os.path.exists(latest_v.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "FILE_NOT_FOUND", "message": "Document file not found or not approved."}
        )

    return FileResponse(path=latest_v.file_path, filename=latest_v.file_name, media_type=latest_v.mime_type)

@router.get("/document-versions/{version_id}/status", response_model=DocumentVersionResponse)
def get_version_status(version_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    version = db.query(DocumentVersion).filter(DocumentVersion.id == version_id).first()
    if not version or not user_can_access_document(user, version.document, db):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "VERSION_NOT_FOUND", "message": "Version not found or access denied."}
        )
    return DocumentVersionResponse.model_validate(version)

# Review Endpoints
@router.get("/reviews/pending", response_model=List[DocumentVersionResponse])
def list_pending_reviews(
    user: User = Depends(RoleChecker([RoleName.REVIEWER, RoleName.ADMIN])),
    db: Session = Depends(get_db)
):
    pending = db.query(DocumentVersion).filter(DocumentVersion.status == DocumentStatus.PENDING_REVIEW).order_by(DocumentVersion.created_at.asc()).all()
    return [DocumentVersionResponse.model_validate(v) for v in pending]

@router.post("/document-versions/{version_id}/review", response_model=DocumentVersionResponse)
def review_document_version(
    version_id: str,
    req: ReviewRequest,
    user: User = Depends(RoleChecker([RoleName.REVIEWER, RoleName.ADMIN])),
    db: Session = Depends(get_db)
):
    version = db.query(DocumentVersion).filter(DocumentVersion.id == version_id).first()
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "VERSION_NOT_FOUND", "message": "Document version not found."}
        )

    # Anti self-approval enforcement
    if settings.REQUIRE_INDEPENDENT_APPROVAL and version.created_by_user_id == user.id:
        roles = get_user_role_names(user, db)
        if RoleName.ADMIN.value not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "SELF_APPROVAL_FORBIDDEN", "message": "Policy prohibits approving your own uploaded document."}
            )

    if req.status not in [DocumentStatus.APPROVED, DocumentStatus.REJECTED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_STATUS", "message": "Review status must be approved or rejected."}
        )

    version.status = req.status
    review = DocumentReview(
        document_version_id=version.id,
        reviewer_user_id=user.id,
        status=req.status,
        comments=req.comments
    )
    db.add(review)

    # Audit log
    audit = AuditLog(
        user_id=user.id,
        action=f"DOCUMENT_{req.status.value.upper()}",
        target_type="document_version",
        target_id=version.id,
        details=json.dumps({"comments": req.comments})
    )
    db.add(audit)
    db.commit()
    db.refresh(version)
    return DocumentVersionResponse.model_validate(version)
