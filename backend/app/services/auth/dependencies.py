from fastapi import Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import List, Optional
from app.db.session import get_db
from app.core.config import settings
from app.models.entities import User, Role, UserRole, RoleName, Document, DocumentPermission, ApprovalStatus
from app.schemas.contracts import UserResponse
from app.services.auth.session import get_session_data

def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    # 1. Try reading cookie
    session_token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    
    # 2. Allow Authorization Bearer token as alternative for API clients
    if not session_token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            session_token = auth_header.split(" ")[1]

    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "AUTHENTICATION_REQUIRED", "message": "Authentication credentials were not provided."}
        )

    session_data = get_session_data(session_token)
    if not session_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "SESSION_EXPIRED", "message": "Session has expired or is invalid. Please log in again."}
        )

    user = db.query(User).filter(User.id == session_data["user_id"]).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "USER_NOT_FOUND", "message": "User not found."}
        )

    if user.approval_status != ApprovalStatus.APPROVED.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "ACCOUNT_NOT_APPROVED", "message": "Your registration has not been fully approved yet."}
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "ACCOUNT_INACTIVE", "message": "User account is disabled."}
        )

    # Scope effective roles for this request if user logged in with a specific role
    user._active_role = session_data.get("active_role")
    return user

def get_assigned_role_names(user: User, db: Session) -> List[str]:
    roles = db.query(Role.name).join(UserRole, UserRole.role_id == Role.id).filter(UserRole.user_id == user.id).all()
    return [r[0] for r in roles]

def get_user_role_names(user: User, db: Session) -> List[str]:
    active_role = getattr(user, "_active_role", None)
    if active_role:
        return [active_role]
    return get_assigned_role_names(user, db)

def build_user_response(user: User, db: Session, active_role: Optional[str] = None) -> UserResponse:
    effective_active_role = active_role if active_role is not None else getattr(user, "_active_role", None)
    roles = [effective_active_role] if effective_active_role else get_assigned_role_names(user, db)
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        approval_status=user.approval_status,
        requested_role=user.requested_role,
        department_id=user.department_id,
        department_name=user.department.name if user.department else None,
        roles=roles,
        active_role=effective_active_role,
    )

def is_hr_manager(user: User, db: Session) -> bool:
    roles = get_user_role_names(user, db)
    if RoleName.DEPARTMENT_MANAGER.value not in roles:
        return False
    return bool(user.department and user.department.name.strip().lower() == "human resources")

def require_hr_or_admin(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
    roles = get_user_role_names(user, db)
    if RoleName.ADMIN.value in roles or is_hr_manager(user, db):
        return user
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={"code": "FORBIDDEN", "message": "Only HR Managers and Administrators may access registration approvals."}
    )

def require_hr_approver(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
    if is_hr_manager(user, db):
        return user
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={"code": "FORBIDDEN", "message": "Only an HR Department Manager may perform HR registration approval."}
    )

class RoleChecker:
    def __init__(self, allowed_roles: List[RoleName]):
        self.allowed_roles = [r.value for r in allowed_roles]

    def __call__(self, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
        user_roles = get_user_role_names(user, db)
        if RoleName.ADMIN.value in user_roles:
            return user
        if not any(role in self.allowed_roles for role in user_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "You do not have permission to perform this action."}
            )
        return user

def user_can_access_document(user: User, document: Document, db: Session) -> bool:
    """
    Centralized Deny-by-default document access rule:
    1. Admin can access all.
    2. Document is company-wide -> all active employees can access.
    3. Document department matches user department -> authorized.
    4. Explicit grant in document_permissions table.
    """
    user_roles = get_user_role_names(user, db)
    if RoleName.ADMIN.value in user_roles:
        return True

    if document.is_company_wide:
        return True

    if document.department_id and user.department_id and document.department_id == user.department_id:
        return True

    # Check explicit permissions
    explicit_grant = db.query(DocumentPermission).filter(
        DocumentPermission.document_id == document.id,
        (
            (DocumentPermission.user_id == user.id) |
            (DocumentPermission.department_id == user.department_id)
        ),
        DocumentPermission.can_read == True
    ).first()

    return explicit_grant is not None
