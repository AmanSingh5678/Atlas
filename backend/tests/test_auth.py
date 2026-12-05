from httpx import AsyncClient
import pytest


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_register_login_refresh_and_me(client: AsyncClient) -> None:
    register_payload = {
        "email": "alice@example.com",
        "password": "StrongPassword123!",
        "full_name": "Alice Developer",
        "organization_name": "Acme Labs",
    }
    reg_res = await client.post("/api/v1/auth/register", json=register_payload)
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert reg_data["email"] == "alice@example.com"
    assert reg_data["default_organization_id"] is not None
    access_token = reg_data["tokens"]["access_token"]
    refresh_token = reg_data["tokens"]["refresh_token"]

    # Duplicate email returns 409
    dup_res = await client.post("/api/v1/auth/register", json=register_payload)
    assert dup_res.status_code == 409

    # Login succeeds
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()

    # Wrong password fails
    bad_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    # Refresh succeeds
    refresh_res = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_res.status_code == 200
    assert "access_token" in refresh_res.json()

    # /users/me without token fails
    unauth_me = await client.get("/api/v1/users/me")
    assert unauth_me.status_code == 401

    # /users/me with token returns memberships
    me_res = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["email"] == "alice@example.com"
    assert len(me_data["memberships"]) == 1
    assert me_data["memberships"][0]["organization_name"] == "Acme Labs"
    assert me_data["memberships"][0]["role"] == "owner"


@pytest.mark.asyncio
async def test_org_workspace_project_crud_and_rbac(client: AsyncClient) -> None:
    # Register owner (Alice)
    alice_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "owner@example.com",
            "password": "StrongPassword123!",
            "full_name": "Owner User",
            "organization_name": "Atlas Org",
        },
    )
    assert alice_res.status_code == 201
    alice_token = alice_res.json()["tokens"]["access_token"]
    org_id = alice_res.json()["default_organization_id"]
    alice_headers = {"Authorization": f"Bearer {alice_token}"}

    # Register second user (Bob)
    bob_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "viewer@example.com",
            "password": "StrongPassword123!",
            "full_name": "Viewer User",
        },
    )
    assert bob_res.status_code == 201
    bob_id = bob_res.json()["user_id"]
    bob_token = bob_res.json()["tokens"]["access_token"]
    bob_headers = {"Authorization": f"Bearer {bob_token}"}

    # Bob cannot read Alice's org before being added
    forbidden_org = await client.get(f"/api/v1/organizations/{org_id}", headers=bob_headers)
    assert forbidden_org.status_code == 403

    # Alice adds Bob as viewer
    add_res = await client.post(
        f"/api/v1/organizations/{org_id}/members",
        json={"email": "viewer@example.com", "role": "viewer"},
        headers=alice_headers,
    )
    assert add_res.status_code == 201
    assert add_res.json()["role"] == "viewer"

    # Alice creates a workspace & project
    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"organization_id": org_id, "name": "Core Platform", "description": "Main workspace"},
        headers=alice_headers,
    )
    assert ws_res.status_code == 201
    ws_id = ws_res.json()["id"]

    proj_res = await client.post(
        "/api/v1/projects",
        json={"workspace_id": ws_id, "name": "Atlas API", "description": "Backend service"},
        headers=alice_headers,
    )
    assert proj_res.status_code == 201
    proj_id = proj_res.json()["id"]

    # Bob (viewer) can read workspace and project
    assert (await client.get(f"/api/v1/workspaces/{ws_id}", headers=bob_headers)).status_code == 200
    assert (await client.get(f"/api/v1/projects/{proj_id}", headers=bob_headers)).status_code == 200

    # Bob (viewer) cannot create a project or update org
    assert (
        await client.post(
            "/api/v1/projects",
            json={"workspace_id": ws_id, "name": "Blocked Project"},
            headers=bob_headers,
        )
    ).status_code == 403
    assert (
        await client.patch(
            f"/api/v1/organizations/{org_id}",
            json={"name": "Hijacked"},
            headers=bob_headers,
        )
    ).status_code == 403

    # Alice promotes Bob to member -> Bob can now create a project
    promote_res = await client.patch(
        f"/api/v1/organizations/{org_id}/members/{bob_id}",
        json={"role": "member"},
        headers=alice_headers,
    )
    assert promote_res.status_code == 200
    assert promote_res.json()["role"] == "member"

    bob_proj = await client.post(
        "/api/v1/projects",
        json={"workspace_id": ws_id, "name": "Member Project"},
        headers=bob_headers,
    )
    assert bob_proj.status_code == 201

    # Member cannot delete a project (requires admin+), Owner can
    assert (await client.delete(f"/api/v1/projects/{proj_id}", headers=bob_headers)).status_code == 403
    assert (await client.delete(f"/api/v1/projects/{proj_id}", headers=alice_headers)).status_code == 204
