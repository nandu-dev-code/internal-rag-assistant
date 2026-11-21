import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.mark.asyncio
async def test_question_with_clear_answer_in_document():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # 1. Login as HR Manager and upload remote work policy
        hr_login = await ac.post("/api/v1/auth/login", json={
            "email": "hrmanager@company.internal",
            "password": "ManagerSecure123!"
        })
        hr_cookies = hr_login.cookies

        policy_text = (
            "Work From Home Guidelines:\n\n"
            "# Purpose\n"
            "Guidelines on remote work options.\n\n"
            "# Standard arrangement\n"
            "Eligible employees may work remotely up to 2 days per week with manager approval.\n\n"
            "# Equipment\n"
            "Employees will be issued a company laptop and VPN access."
        )
        files = {"file": ("wfh_policy.txt", policy_text.encode("utf-8"), "text/plain")}
        data = {
            "title": "Remote Work Policy",
            "description": "Rules for working remotely",
            "is_company_wide": "true"
        }
        upload_resp = await ac.post("/api/v1/documents", data=data, files=files, cookies=hr_cookies)
        assert upload_resp.status_code == 202
        doc_id = upload_resp.json()["id"]

        # 2. Reviewer approves document
        rev_login = await ac.post("/api/v1/auth/login", json={
            "email": "reviewer@company.internal",
            "password": "ReviewerPass123!"
        })
        pending = await ac.get("/api/v1/reviews/pending", cookies=rev_login.cookies)
        version_id = [p["id"] for p in pending.json() if p["document_id"] == doc_id][0]
        await ac.post(f"/api/v1/document-versions/{version_id}/review", json={
            "status": "approved",
            "comments": "Approved"
        }, cookies=rev_login.cookies)

        # 3. Employee asks question with clear answer in document
        emp_login = await ac.post("/api/v1/auth/login", json={
            "email": "employee@company.internal",
            "password": "EmployeePass123!"
        })
        emp_cookies = emp_login.cookies

        res = await ac.post("/api/v1/questions", json={
            "question": "How many days per week can eligible employees work remotely?"
        }, cookies=emp_cookies)

        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "answered"
        # Direct answer check: Should contain direct sentence, NOT metadata header
        assert "up to 2 days per week" in data["answer"]
        assert "Guidelines on remote work options" not in data["answer"]
        assert len(data["citations"]) == 1
        citation = data["citations"][0]
        assert citation["title"] == "Remote Work Policy"
        assert citation["section_title"] == "Standard arrangement"
        assert "up to 2 days per week" in citation["supporting_text"]

@pytest.mark.asyncio
async def test_question_whose_answer_is_absent():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        emp_login = await ac.post("/api/v1/auth/login", json={
            "email": "employee@company.internal",
            "password": "EmployeePass123!"
        })
        emp_cookies = emp_login.cookies

        # Question completely unmentioned in approved documents
        res = await ac.post("/api/v1/questions", json={
            "question": "What is the reimbursement budget for ergonomic standing desks in home offices?"
        }, cookies=emp_cookies)

        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "insufficient_evidence"
        assert "do not provide sufficient information" in data["answer"]
        assert len(data["citations"]) == 0

@pytest.mark.asyncio
async def test_irrelevant_retrieved_chunk_rejection():
    """
    Verifies that if a query matches generic words that only appear in irrelevant contexts,
    the pipeline refuses to hallucinate and rejects insufficient evidence.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        emp_login = await ac.post("/api/v1/auth/login", json={
            "email": "employee@company.internal",
            "password": "EmployeePass123!"
        })
        emp_cookies = emp_login.cookies

        res = await ac.post("/api/v1/questions", json={
            "question": "What is the discount rate for employee gym memberships?"
        }, cookies=emp_cookies)

        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "insufficient_evidence"
        assert len(data["citations"]) == 0

@pytest.mark.asyncio
async def test_restricted_documents_denial_for_unauthorized_users():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # 1. HR Manager uploads Finance-only compensation guide
        hr_login = await ac.post("/api/v1/auth/login", json={
            "email": "hrmanager@company.internal",
            "password": "ManagerSecure123!"
        })
        policy_text = (
            "# Executive Bonus Tiers\n"
            "Restricted HR & Finance only. Directors receive 40% target annual performance bonus."
        )
        files = {"file": ("bonus_tiers.txt", policy_text.encode("utf-8"), "text/plain")}
        data = {
            "title": "Confidential Bonus Tiers",
            "description": "Restricted compensation details",
            "is_company_wide": "false"  # Department restricted
        }
        upload_resp = await ac.post("/api/v1/documents", data=data, files=files, cookies=hr_login.cookies)
        doc_id = upload_resp.json()["id"]

        # Reviewer approves
        rev_login = await ac.post("/api/v1/auth/login", json={
            "email": "reviewer@company.internal",
            "password": "ReviewerPass123!"
        })
        pending = await ac.get("/api/v1/reviews/pending", cookies=rev_login.cookies)
        version_id = [p["id"] for p in pending.json() if p["document_id"] == doc_id][0]
        await ac.post(f"/api/v1/document-versions/{version_id}/review", json={
            "status": "approved",
            "comments": "Approved"
        }, cookies=rev_login.cookies)

        # 2. Standard Employee (Engineering) asks about executive bonuses
        emp_login = await ac.post("/api/v1/auth/login", json={
            "email": "employee@company.internal",
            "password": "EmployeePass123!"
        })
        res = await ac.post("/api/v1/questions", json={
            "question": "What is the executive target annual performance bonus percentage for directors?"
        }, cookies=emp_login.cookies)

        assert res.status_code == 200
        data = res.json()
        # Must refuse with insufficient evidence and zero disclosures
        assert data["status"] == "insufficient_evidence"
        assert "40%" not in data["answer"]
        assert len(data["citations"]) == 0
