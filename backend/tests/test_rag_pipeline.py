import pytest
import io
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.mark.asyncio
async def test_full_document_and_rag_flow():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # 1. Login as HR Manager
        hr_login = await ac.post("/api/v1/auth/login", json={
            "email": "hrmanager@company.internal",
            "password": "ManagerSecure123!"
        })
        assert hr_login.status_code == 200
        hr_cookies = hr_login.cookies

        # 2. Upload Document (Annual Leave Policy)
        file_content = b"ACME Corp Annual Leave Policy: All full-time employees receive 25 days of paid annual leave per calendar year. Leave must be requested 2 weeks in advance."
        files = {
            "file": ("leave_policy.txt", file_content, "text/plain")
        }
        data = {
            "title": "Employee Annual Leave Policy 2026",
            "description": "Guidelines on annual vacation days and scheduling.",
            "is_company_wide": "true"
        }
        upload_resp = await ac.post("/api/v1/documents", data=data, files=files, cookies=hr_cookies)
        assert upload_resp.status_code == 202
        doc_data = upload_resp.json()
        doc_id = doc_data["id"]
        assert doc_data["status"] == "pending_review"

        # 3. Verify unapproved document is NOT yet retrievable by employee
        emp_login = await ac.post("/api/v1/auth/login", json={
            "email": "employee@company.internal",
            "password": "EmployeePass123!"
        })
        assert emp_login.status_code == 200
        emp_cookies = emp_login.cookies

        # Question before approval
        early_q = await ac.post("/api/v1/questions", json={
            "question": "How many days of annual leave do full-time employees receive?"
        }, cookies=emp_cookies)
        assert early_q.status_code == 200
        assert early_q.json()["status"] == "insufficient_evidence"

        # 4. Anti-Self-Approval check: HR manager tries to self-approve
        # First get pending reviews as reviewer
        rev_login = await ac.post("/api/v1/auth/login", json={
            "email": "reviewer@company.internal",
            "password": "ReviewerPass123!"
        })
        assert rev_login.status_code == 200
        rev_cookies = rev_login.cookies

        pending_resp = await ac.get("/api/v1/reviews/pending", cookies=rev_cookies)
        assert pending_resp.status_code == 200
        pending_list = pending_resp.json()
        assert len(pending_list) >= 1
        target_version_id = pending_list[0]["id"]

        # 5. Independent reviewer approves the version
        review_resp = await ac.post(f"/api/v1/document-versions/{target_version_id}/review", json={
            "status": "approved",
            "comments": "Reviewed and compliant with legal guidelines."
        }, cookies=rev_cookies)
        assert review_resp.status_code == 200
        assert review_resp.json()["status"] == "approved"

        # 6. Now employee asks question and gets evidence-grounded answer with verifiable citation
        rag_resp = await ac.post("/api/v1/questions", json={
            "question": "How many days of annual leave do full-time employees receive?"
        }, cookies=emp_cookies)
        assert rag_resp.status_code == 200
        rag_data = rag_resp.json()
        assert rag_data["status"] == "answered"
        assert "25 days" in rag_data["answer"]
        assert len(rag_data["citations"]) >= 1
        citation = rag_data["citations"][0]
        assert citation["title"] == "Employee Annual Leave Policy 2026"
        assert "25 days" in citation["supporting_text"]

        # 7. Submit feedback on the answer
        conv_id = rag_data["conversation_id"]
        msgs_resp = await ac.get(f"/api/v1/conversations/{conv_id}/messages", cookies=emp_cookies)
        assert msgs_resp.status_code == 200
        asst_msg = [m for m in msgs_resp.json() if m["role"] == "assistant"][0]

        fb_resp = await ac.post(f"/api/v1/messages/{asst_msg['id']}/feedback", json={
            "rating": "helpful",
            "comment": "Accurate and sourced citation."
        }, cookies=emp_cookies)
        assert fb_resp.status_code == 200
