import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.mark.asyncio
async def test_cross_department_access_denial():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # 1. Login as HR Manager
        hr_login = await ac.post("/api/v1/auth/login", json={
            "email": "hrmanager@company.internal",
            "password": "ManagerSecure123!"
        })
        hr_cookies = hr_login.cookies

        # 2. Upload restricted HR-only salary document (is_company_wide = False)
        file_content = b"HR Confidential Salary Bands: Executive tier compensation is restricted to Level 7 and above. Confidential HR data."
        files = {"file": ("salary_bands.txt", file_content, "text/plain")}
        data = {
            "title": "Confidential Salary Bands 2026",
            "is_company_wide": "false"  # Only HR department
        }
        upload_resp = await ac.post("/api/v1/documents", data=data, files=files, cookies=hr_cookies)
        doc_data = upload_resp.json()
        doc_id = doc_data["id"]

        # 3. Reviewer approves it
        rev_login = await ac.post("/api/v1/auth/login", json={
            "email": "reviewer@company.internal",
            "password": "ReviewerPass123!"
        })
        pending = await ac.get("/api/v1/reviews/pending", cookies=rev_login.cookies)
        version_id = [p["id"] for p in pending.json() if p["document_id"] == doc_id][0]
        await ac.post(f"/api/v1/document-versions/{version_id}/review", json={
            "status": "approved",
            "comments": "Approved for HR scope."
        }, cookies=rev_login.cookies)

        # 4. Standard Employee (in Engineering) tries to ask about HR confidential salary bands
        emp_login = await ac.post("/api/v1/auth/login", json={
            "email": "employee@company.internal",
            "password": "EmployeePass123!"
        })
        emp_cookies = emp_login.cookies

        q_resp = await ac.post("/api/v1/questions", json={
            "question": "What is the executive tier salary band?"
        }, cookies=emp_cookies)
        
        # Zero unauthorized disclosure check: Must refuse with insufficient_evidence and 0 citations
        assert q_resp.status_code == 200
        q_data = q_resp.json()
        assert q_data["status"] == "insufficient_evidence"
        assert len(q_data["citations"]) == 0
        assert "Level 7" not in q_data["answer"]

        # 5. Direct URL / ID access denial check
        direct_resp = await ac.get(f"/api/v1/documents/{doc_id}", cookies=emp_cookies)
        assert direct_resp.status_code == 404  # Nondisclosure of restricted document

        download_resp = await ac.get(f"/api/v1/documents/{doc_id}/download", cookies=emp_cookies)
        assert download_resp.status_code == 404

        # 6. Admin access check: Admin attempts admin-only endpoint vs Employee attempting admin endpoint
        emp_admin_resp = await ac.get("/api/v1/admin/users", cookies=emp_cookies)
        assert emp_admin_resp.status_code == 403  # Forbidden

        admin_login = await ac.post("/api/v1/auth/login", json={
            "email": "admin@company.internal",
            "password": "AdminSecurePass123!"
        })
        admin_resp = await ac.get("/api/v1/admin/users", cookies=admin_login.cookies)
        assert admin_resp.status_code == 200
