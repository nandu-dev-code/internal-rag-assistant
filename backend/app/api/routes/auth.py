from typing import List
from fastapi import APIRouter, Depends, HTTPException, Response, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session
import json
from app.db.session import get_db
from app.core.config import settings
from app.core.security import verify_password, hash_password
from app.models.entities import User, AuditLog, Department, RoleName, ApprovalStatus
from app.schemas.contracts import (
    LoginRequest, RegisterRequest, RegisterResponse, UserResponse, DepartmentResponse
)
from app.services.auth.session import create_session, revoke_session
from app.services.auth.dependencies import (
    get_current_user, get_assigned_role_names, build_user_response
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.get("/departments", response_model=List[DepartmentResponse])
def list_public_departments(db: Session = Depends(get_db)):
    """Public list of company departments for the employee registration form."""
    return db.query(Department).order_by(Department.name.asc()).all()

@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
def register(reg_req: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    normalized_email = reg_req.email.strip().lower()
    existing = db.query(User).filter(func.lower(User.email) == normalized_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "EMAIL_ALREADY_EXISTS", "message": "An account with this email already exists."}
        )

    if reg_req.requested_role == RoleName.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "ROLE_NOT_SELF_ASSIGNABLE", "message": "Administrator role cannot be requested during self-registration."}
        )

    dept = db.query(Department).filter(Department.id == reg_req.department_id).first()
    if not dept:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "DEPARTMENT_NOT_FOUND", "message": "Selected department was not found."}
        )

    user = User(
        email=normalized_email,
        hashed_password=hash_password(reg_req.password),
        full_name=reg_req.full_name.strip(),
        is_active=False,
        approval_status=ApprovalStatus.PENDING_HR.value,
        requested_role=reg_req.requested_role.value,
        department_id=dept.id,
    )
    db.add(user)
    db.flush()

    db.add(AuditLog(
        user_id=user.id,
        action="USER_REGISTER_REQUEST",
        target_type="user",
        target_id=user.id,
        details=json.dumps({
            "email": normalized_email,
            "department": dept.name,
            "requested_role": reg_req.requested_role.value,
        }),
        ip_address=request.client.host if request.client else None,
    ))
    db.commit()
    db.refresh(user)

    return RegisterResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        department_id=dept.id,
        department_name=dept.name,
        requested_role=user.requested_role,
        approval_status=user.approval_status,
        message="Registration submitted. Waiting for HR and Administrator approval before login."
    )

@router.post("/login", response_model=UserResponse)
def login(login_req: LoginRequest, response: Response, request: Request, db: Session = Depends(get_db)):
    normalized_email = login_req.email.strip().lower()
    user = db.query(User).filter(func.lower(User.email) == normalized_email).first()
    
    # Secure constant-time/generic failure
    if not user or not verify_password(login_req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_CREDENTIALS", "message": "Invalid email or password."}
        )

    if user.approval_status == ApprovalStatus.PENDING_HR.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "PENDING_HR_APPROVAL", "message": "Your registration is pending HR approval."}
        )

    if user.approval_status == ApprovalStatus.PENDING_ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "PENDING_ADMIN_APPROVAL", "message": "HR approved your registration. Pending final Administrator approval."}
        )

    if user.approval_status == ApprovalStatus.REJECTED.value:
        reason = f" Reason: {user.rejection_reason}" if user.rejection_reason else ""
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "REGISTRATION_REJECTED", "message": f"Your registration was rejected.{reason}"}
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "ACCOUNT_DISABLED", "message": "This account has been disabled."}
        )

    assigned_roles = get_assigned_role_names(user, db)
    active_role = None
    if login_req.role is not None:
        if login_req.role.value not in assigned_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "ROLE_NOT_ASSIGNED",
                    "message": f"Your account is not authorized for the '{login_req.role.value}' role."
                }
            )
        active_role = login_req.role.value

    session_token = create_session(user.id, active_role=active_role)
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=session_token,
        max_age=settings.SESSION_MAX_AGE_SECONDS,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/"
    )

    # Audit log
    audit = AuditLog(
        user_id=user.id,
        action="AUTH_LOGIN_SUCCESS",
        target_type="user",
        target_id=user.id,
        details=json.dumps({"role": active_role}) if active_role else None,
        ip_address=request.client.host if request.client else None
    )
    db.add(audit)
    db.commit()

    return build_user_response(user, db, active_role=active_role)

@router.post("/logout")
def logout(request: Request, response: Response):
    session_token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if session_token:
        revoke_session(session_token)

    response.delete_cookie(
        key=settings.SESSION_COOKIE_NAME,
        path="/"
    )
    return {"status": "success", "message": "Logged out successfully."}

@router.get("/me", response_model=UserResponse)
def get_current_user_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return build_user_response(user, db)
