from fastapi import APIRouter, Depends, HTTPException, Response, Request, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.config import settings
from app.core.security import verify_password
from app.models.entities import User, AuditLog
from app.schemas.contracts import LoginRequest, UserResponse
from app.services.auth.session import create_session, revoke_session
from app.services.auth.dependencies import get_current_user, get_user_role_names

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=UserResponse)
def login(login_req: LoginRequest, response: Response, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == login_req.email).first()
    
    # Secure constant-time/generic failure
    if not user or not verify_password(login_req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_CREDENTIALS", "message": "Invalid email or password."}
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "ACCOUNT_DISABLED", "message": "This account has been disabled."}
        )

    session_token = create_session(user.id)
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
        ip_address=request.client.host if request.client else None
    )
    db.add(audit)
    db.commit()

    roles = get_user_role_names(user, db)
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        department_id=user.department_id,
        department_name=user.department.name if user.department else None,
        roles=roles
    )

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
    roles = get_user_role_names(user, db)
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        department_id=user.department_id,
        department_name=user.department.name if user.department else None,
        roles=roles
    )
