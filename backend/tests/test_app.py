def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == "connected"

def test_login_and_me(client):
    response = client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": "StrongPass123!"})
    assert response.status_code == 200
    token = response.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["role"] == "super_admin"

def test_admin_can_create_user(client):
    login = client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": "StrongPass123!"})
    token = login.json()["access_token"]
    created = client.post(
        "/api/v1/admin/users",
        headers={"Authorization": f"Bearer {token}"},
        json={"email": "user@example.com", "full_name": "Test User", "password": "AnotherPass123!", "role": "user", "custom_permissions": []},
    )
    assert created.status_code == 201
    assert created.json()["email"] == "user@example.com"
