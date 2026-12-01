import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.asyncio
async def test_registration_hr_and_admin_approval_and_role_login():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # 1. Fetch public departments
        dept_resp = await ac.get("/api/v1/auth/departments")
        assert dept_resp.status_code == 200
        depts = dept_resp.json()
        eng_dept = next(d for d in depts if d["name"] == "Engineering")

        # 2. Cannot self-register as administrator
        bad_reg = await ac.post("/api/v1/auth/register", json={
            "email": "attacker@company.internal",
            "password": "StrongPassword123!",
            "full_name": "Bad Actor",
            "department_id": eng_dept["id"],
            "requested_role": "administrator",
        })
        assert bad_reg.status_code == 400

        # 3. Register new employee
        reg_resp = await ac.post("/api/v1/auth/register", json={
            "email": "new.dev@company.internal",
            "password": "NewDevPassword123!",
            "full_name": "New Developer",
            "department_id": eng_dept["id"],
            "requested_role": "employee",
        })
        assert reg_resp.status_code == 201
        reg_data = reg_resp.json()
        assert reg_data["approval_status"] == "pending_hr"
        new_user_id = reg_data["id"]

        # 4. Login blocked while pending HR approval
        login_pending_hr = await ac.post("/api/v1/auth/login", json={
            "email": "new.dev@company.internal",
            "password": "NewDevPassword123!",
            "role": "employee",
        })
        assert login_pending_hr.status_code == 403
        assert login_pending_hr.json()["detail"]["code"] == "PENDING_HR_APPROVAL"

        # 5. Admin cannot skip HR stage
        admin_login = await ac.post("/api/v1/auth/login", json={
            "email": "admin@company.internal",
            "password": "AdminSecurePass123!",
            "role": "administrator",
        })
        assert admin_login.status_code == 200
        skip_hr = await ac.post(
            f"/api/v1/registrations/{new_user_id}/admin-approve",
            json={},
            cookies=admin_login.cookies,
        )
        assert skip_hr.status_code == 400

        # 6. Standard employee cannot access registrations queue or HR approve
        emp_login = await ac.post("/api/v1/auth/login", json={
            "email": "employee@company.internal",
            "password": "EmployeePass123!",
            "role": "employee",
        })
        assert emp_login.status_code == 200
        forbidden_queue = await ac.get("/api/v1/registrations/pending", cookies=emp_login.cookies)
        assert forbidden_queue.status_code == 403

        # 7. HR Manager logs in with department_manager role and approves stage 1
        hr_login = await ac.post("/api/v1/auth/login", json={
            "email": "hrmanager@company.internal",
            "password": "ManagerSecure123!",
            "role": "department_manager",
        })
        assert hr_login.status_code == 200

        pending_resp = await ac.get("/api/v1/registrations/pending", cookies=hr_login.cookies)
        assert pending_resp.status_code == 200
        assert any(u["id"] == new_user_id for u in pending_resp.json())

        hr_approve = await ac.post(
            f"/api/v1/registrations/{new_user_id}/hr-approve",
            json={"comments": "Verified employment offer"},
            cookies=hr_login.cookies,
        )
        assert hr_approve.status_code == 200
        assert hr_approve.json()["approval_status"] == "pending_admin"

        # 8. Login blocked while pending Admin approval
        login_pending_admin = await ac.post("/api/v1/auth/login", json={
            "email": "new.dev@company.internal",
            "password": "NewDevPassword123!",
            "role": "employee",
        })
        assert login_pending_admin.status_code == 403
        assert login_pending_admin.json()["detail"]["code"] == "PENDING_ADMIN_APPROVAL"

        # 9. HR cannot perform Admin final approval
        hr_cannot_admin = await ac.post(
            f"/api/v1/registrations/{new_user_id}/admin-approve",
            json={},
            cookies=hr_login.cookies,
        )
        assert hr_cannot_admin.status_code == 403

        # 10. Admin performs final approval
        admin_approve = await ac.post(
            f"/api/v1/registrations/{new_user_id}/admin-approve",
            json={"roles": ["employee"], "comments": "Activated account"},
            cookies=admin_login.cookies,
        )
        assert admin_approve.status_code == 200
        assert admin_approve.json()["approval_status"] == "approved"

        # 11. Role-based login enforcement
        wrong_role_login = await ac.post("/api/v1/auth/login", json={
            "email": "new.dev@company.internal",
            "password": "NewDevPassword123!",
            "role": "administrator",
        })
        assert wrong_role_login.status_code == 403
        assert wrong_role_login.json()["detail"]["code"] == "ROLE_NOT_ASSIGNED"

        good_login = await ac.post("/api/v1/auth/login", json={
            "email": "new.dev@company.internal",
            "password": "NewDevPassword123!",
            "role": "employee",
        })
        assert good_login.status_code == 200
        assert good_login.json()["active_role"] == "employee"
        assert good_login.json()["roles"] == ["employee"]

        # HR Manager logging in as 'employee' is scoped to employee role only
        hr_as_emp = await ac.post("/api/v1/auth/login", json={
            "email": "hrmanager@company.internal",
            "password": "ManagerSecure123!",
            "role": "employee",
        })
        assert hr_as_emp.status_code == 200
        assert hr_as_emp.json()["roles"] == ["employee"]
        scoped_check = await ac.get("/api/v1/registrations/pending", cookies=hr_as_emp.cookies)
        assert scoped_check.status_code == 403


@pytest.mark.asyncio
async def test_registration_rejection_flow():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        depts = (await ac.get("/api/v1/auth/departments")).json()
        eng_dept = next(d for d in depts if d["name"] == "Engineering")

        reg_resp = await ac.post("/api/v1/auth/register", json={
            "email": "contractor@company.internal",
            "password": "ContractorPass123!",
            "full_name": "External Person",
            "department_id": eng_dept["id"],
            "requested_role": "employee",
        })
        assert reg_resp.status_code == 201
        user_id = reg_resp.json()["id"]

        hr_login = await ac.post("/api/v1/auth/login", json={
            "email": "hrmanager@company.internal",
            "password": "ManagerSecure123!",
            "role": "department_manager",
        })
        reject_resp = await ac.post(
            f"/api/v1/registrations/{user_id}/reject",
            json={"reason": "Not a verified corporate employee"},
            cookies=hr_login.cookies,
        )
        assert reject_resp.status_code == 200
        assert reject_resp.json()["approval_status"] == "rejected"

        login_resp = await ac.post("/api/v1/auth/login", json={
            "email": "contractor@company.internal",
            "password": "ContractorPass123!",
        })
        assert login_resp.status_code == 403
        assert login_resp.json()["detail"]["code"] == "REGISTRATION_REJECTED"
        assert "Not a verified corporate employee" in login_resp.json()["detail"]["message"]
