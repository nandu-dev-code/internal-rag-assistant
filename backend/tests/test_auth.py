import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.config import settings

@pytest.mark.asyncio
async def test_auth_flow():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # 1. Invalid login attempt
        bad_login = await ac.post("/api/v1/auth/login", json={
            "email": "admin@company.internal",
            "password": "WrongPassword!"
        })
        assert bad_login.status_code == 401

        # 2. Valid admin login
        login_resp = await ac.post("/api/v1/auth/login", json={
            "email": "admin@company.internal",
            "password": "AdminSecurePass123!"
        })
        assert login_resp.status_code == 200
        user_data = login_resp.json()
        assert user_data["email"] == "admin@company.internal"
        assert "administrator" in user_data["roles"]
        assert settings.SESSION_COOKIE_NAME in login_resp.cookies

        # 3. Access /auth/me with session cookie
        me_resp = await ac.get("/api/v1/auth/me", cookies=login_resp.cookies)
        assert me_resp.status_code == 200
        assert me_resp.json()["id"] == user_data["id"]

        # 4. Logout
        logout_resp = await ac.post("/api/v1/auth/logout", cookies=login_resp.cookies)
        assert logout_resp.status_code == 200

        # 5. Verify /auth/me now unauthorized
        after_logout = await ac.get("/api/v1/auth/me", cookies=login_resp.cookies)
        assert after_logout.status_code == 401
