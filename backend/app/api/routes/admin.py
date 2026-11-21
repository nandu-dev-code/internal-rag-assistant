from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.entities import User, Role, UserRole, RoleName, AuditLog, Department
from app.schemas.contracts import UserResponse, UserPermissionUpdate, AuditLogResponse
from app.services.auth.dependencies import RoleChecker, get_user_role_names

router = APIRouter(prefix="/admin", tags=["Administration"])

@router.get("/users", response_model=List[UserResponse])
def list_users(
    admin: User = Depends(RoleChecker([RoleName.ADMIN])),
    db: Session = Depends(get_db)
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    results = []
    for u in users:
        roles = get_user_role_names(u, db)
        results.append(UserResponse(
            id=u.id,
            email=u.email,
            full_name=u.full_name,
            is_active=u.is_active,
            department_id=u.department_id,
            department_name=u.department.name if u.department else None,
            roles=roles
        ))
    return results

@router.patch("/users/{user_id}/permissions", response_model=UserResponse)
def update_user_permissions(
    user_id: str,
    update_req: UserPermissionUpdate,
    admin: User = Depends(RoleChecker([RoleName.ADMIN])),
    db: Session = Depends(get_db)
):
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": "Target user not found."}
        )

    if update_req.department_id is not None:
        target_user.department_id = update_req.department_id

    if update_req.is_active is not None:
        target_user.is_active = update_req.is_active

    # Re-assign roles
    if update_req.roles is not None:
        db.query(UserRole).filter(UserRole.user_id == target_user.id).delete()
        for r_name in update_req.roles:
            role = db.query(Role).filter(Role.name == r_name.value).first()
            if role:
                db.add(UserRole(user_id=target_user.id, role_id=role.id))

    audit = AuditLog(
        user_id=admin.id,
        action="USER_PERMISSIONS_UPDATE",
        target_type="user",
        target_id=target_user.id,
        details=f"Updated roles to {[r.value for r in update_req.roles]}"
    )
    db.add(audit)
    db.commit()
    db.refresh(target_user)

    roles = get_user_role_names(target_user, db)
    return UserResponse(
        id=target_user.id,
        email=target_user.email,
        full_name=target_user.full_name,
        is_active=target_user.is_active,
        department_id=target_user.department_id,
        department_name=target_user.department.name if target_user.department else None,
        roles=roles
    )

@router.get("/audit-logs", response_model=List[AuditLogResponse])
def get_audit_logs(
    limit: int = 50,
    admin: User = Depends(RoleChecker([RoleName.ADMIN])),
    db: Session = Depends(get_db)
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [AuditLogResponse.model_validate(log) for log in logs]
