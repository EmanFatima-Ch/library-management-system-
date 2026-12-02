def test_users_admin_role_guards(client, member, admin):
    client.post("/api/auth/login", json={"email": member.email, "password": "secret1"})
    assert client.get("/api/users").status_code == 403
    assert client.post("/api/users", json={
        "name": "X", "email": "x@example.com", "password": "secret1",
    }).status_code == 403
    client.post("/api/auth/logout")
    client.post("/api/auth/login", json={"email": admin.email, "password": "secret1"})
    assert client.get("/api/users").status_code == 200


def test_create_update_validate_duplicate(admin_client):
    assert admin_client.post("/api/users", json={
        "name": "", "email": "bad", "password": "123",
    }).status_code == 400
    assert admin_client.post("/api/users", json={
        "name": "X", "email": "x@example.com", "password": "secret1", "role": "owner",
    }).status_code == 400
    created = admin_client.post("/api/users", json={
        "name": "Created", "email": "created@example.com",
        "password": "secret1", "role": "member",
    })
    assert created.status_code == 201
    user_id = created.get_json()["user"]["id"]
    duplicate = admin_client.post("/api/users", json={
        "name": "Duplicate", "email": "created@example.com", "password": "secret1",
    })
    assert duplicate.status_code == 409
    assert admin_client.patch(f"/api/users/{user_id}", json={"role": "admin"}).status_code == 200
    assert admin_client.patch(f"/api/users/{user_id}", json={"is_active": False}).status_code == 200
    assert admin_client.patch("/api/users/999999", json={"role": "member"}).status_code == 404


def test_admin_cannot_demote_or_deactivate_self(admin_client, admin):
    assert admin_client.patch(f"/api/users/{admin.id}", json={"role": "member"}).status_code == 400
    assert admin_client.patch(f"/api/users/{admin.id}", json={"is_active": False}).status_code == 400
