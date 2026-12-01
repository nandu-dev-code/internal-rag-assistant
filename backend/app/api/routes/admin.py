import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.entities import (
    User, Role, UserRole, RoleName, AuditLog, Department, ApprovalStatus, utc_now
)
from app.schemas.contracts import (
    UserResponse, UserPermissionUpdate, AuditLogResponse,
    PendingRegistrationResponse, RegistrationDecisionRequest, RegistrationRejectRequest
)
from app.services.auth.dependencies import (
    RoleChecker, get_user_role_names, build_user_response,
    require_hr_or_admin, require_hr_approver
)

router = APIRouter(prefix="/admin", tags=["Administration"])
registrations_router = APIRouter(prefix="/registrations", tags=["Registration Approvals"])

def _to_pending_registration_response(u: User) -> PendingRegistrationResponse:
    return PendingRegistrationResponse(
        id=u.id,
        email=u.email,
        full_name=u.full_name,
        department_id=u.department_id,
        department_name=u.department.name if u.department else None,
        requested_role=u.requested_role,
        approval_status=u.approval_status,
        hr_approved_at=u.hr_approved_at,
        admin_approved_at=u.admin_approved_at,
        rejection_reason=u.rejection_reason,
        created_at=u.created_at,
    )

@router.get("/users", response_model=List[UserResponse])
def list_users(
    admin: User = Depends(RoleChecker([RoleName.ADMIN])),
    db: Session = Depends(get_db)
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [build_user_response(u, db) for u in users]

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

    return build_user_response(target_user, db)

@router.get("/audit-logs", response_model=List[AuditLogResponse])
def get_audit_logs(
    limit: int = 50,
    admin: User = Depends(RoleChecker([RoleName.ADMIN])),
    db: Session = Depends(get_db)
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [AuditLogResponse.model_validate(log) for log in logs]

# Two-Stage Employee Registration Approval Routes (HR -> Admin)
@registrations_router.get("/pending", response_model=List[PendingRegistrationResponse])
def list_pending_registrations(
    status_filter: Optional[str] = None,
    reviewer: User = Depends(require_hr_or_admin),
    db: Session = Depends(get_db)
):
    query = db.query(User).filter(User.approval_status != ApprovalStatus.APPROVED.value)
    if status_filter:
        query = query.filter(User.approval_status == status_filter)
    users = query.order_by(User.created_at.desc()).all()
    return [_to_pending_registration_response(u) for u in users]

@registrations_router.post("/{user_id}/hr-approve", response_model=PendingRegistrationResponse)
def hr_approve_registration(
    user_id: str,
    req: RegistrationDecisionRequest = RegistrationDecisionRequest(),
    hr_user: User = Depends(require_hr_approver),
    db: Session = Depends(get_db)
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": "Registration request not found."}
        )
    if target.approval_status != ApprovalStatus.PENDING_HR.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_STAGE", "message": "User is not awaiting HR approval."}
        )

    if req.department_id:
        dept = db.query(Department).filter(Department.id == req.department_id).first()
        if not dept:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail={"code": "DEPARTMENT_NOT_FOUND", "message": "Department not found."})
        target.department_id = dept.id

    target.approval_status = ApprovalStatus.PENDING_ADMIN.value
    target.hr_approved_by_user_id = hr_user.id
    target.hr_approved_at = utc_now()

    db.add(AuditLog(
        user_id=hr_user.id,
        action="USER_HR_APPROVED",
        target_type="user",
        target_id=target.id,
        details=json.dumps({"comments": req.comments, "next_stage": ApprovalStatus.PENDING_ADMIN.value})
    ))
    db.commit()
    db.refresh(target)
    return _to_pending_registration_response(target)

@registrations_router.post("/{user_id}/admin-approve", response_model=PendingRegistrationResponse)
def admin_approve_registration(
    user_id: str,
    req: RegistrationDecisionRequest = RegistrationDecisionRequest(),
    admin: User = Depends(RoleChecker([RoleName.ADMIN])),
    db: Session = Depends(get_db)
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": "Registration request not found."}
        )
    if target.approval_status != ApprovalStatus.PENDING_ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_STAGE", "message": "HR approval is required before Administrator final approval."}
        )

    if req.department_id:
        dept = db.query(Department).filter(Department.id == req.department_id).first()
        if not dept:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail={"code": "DEPARTMENT_NOT_FOUND", "message": "Department not found."})
        target.department_id = dept.id

    roles_to_assign = req.roles
    if not roles_to_assign:
        fallback = target.requested_role or RoleName.EMPLOYEE.value
        roles_to_assign = [RoleName(fallback)]

    db.query(UserRole).filter(UserRole.user_id == target.id).delete()
    for r_name in roles_to_assign:
        role = db.query(Role).filter(Role.name == r_name.value).first()
        if role:
            db.add(UserRole(user_id=target.id, role_id=role.id))

    target.approval_status = ApprovalStatus.APPROVED.value
    target.is_active = True
    target.admin_approved_by_user_id = admin.id
    target.admin_approved_at = utc_now()
    target.rejection_reason = None

    db.add(AuditLog(
        user_id=admin.id,
        action="USER_ADMIN_APPROVED",
        target_type="user",
        target_id=target.id,
        details=json.dumps({
            "assigned_roles": [r.value for r in roles_to_assign],
            "comments": req.comments
        })
    ))
    db.commit()
    db.refresh(target)
    return _to_pending_registration_response(target)

@registrations_router.post("/{user_id}/reject", response_model=PendingRegistrationResponse)
def reject_registration(
    user_id: str,
    req: RegistrationRejectRequest = RegistrationRejectRequest(),
    reviewer: User = Depends(require_hr_or_admin),
    db: Session = Depends(get_db)
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": "Registration request not found."}
        )
    if target.approval_status == ApprovalStatus.APPROVED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "ALREADY_APPROVED", "message": "Cannot reject an already approved user."}
        )

    reviewer_roles = get_user_role_names(reviewer, db)
    if RoleName.ADMIN.value not in reviewer_roles and target.approval_status != ApprovalStatus.PENDING_HR.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "HR may only reject registrations currently pending HR approval."}
        )

    target.approval_status = ApprovalStatus.REJECTED.value
    target.is_active = False
    target.rejection_reason = req.reason

    db.add(AuditLog(
        user_id=reviewer.id,
        action="USER_REGISTRATION_REJECTED",
        target_type="user",
        target_id=target.id,
        details=json.dumps({"reason": req.reason})
    ))
    db.commit()
    db.refresh(target)
    return _to_pending_registration_response(target)
