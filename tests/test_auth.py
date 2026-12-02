def test_register_validation_and_duplicate(client):
    assert client.post("/api/auth/register", json={}).get_json()["error"]
    assert client.post("/api/auth/register", json={"name": "A", "email": "bad", "password": "123"}).status_code == 400
    created = client.post("/api/auth/register", json={
        "name": "New User", "email": "New@Example.com", "password": "secret1",
    })
    assert created.status_code == 201
    assert created.get_json()["user"]["role"] == "member"
    duplicate = client.post("/api/auth/register", json={
        "name": "Duplicate", "email": "new@example.com", "password": "secret1",
    })
    assert duplicate.status_code == 409


def test_login_inactive_and_logout(client, user_factory):
    inactive = user_factory(name="Inactive", email="inactive@example.com", active=False)
    assert client.post("/api/auth/login", json={
        "email": inactive.email, "password": "secret1",
    }).status_code == 403
    assert client.post("/api/auth/login", json={
        "email": "missing@example.com", "password": "x",
    }).status_code == 401
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/logout").status_code == 200


def test_login_me_and_logout(client, user_factory):
    user = user_factory(name="Member", email="member@example.com")
    response = client.post("/api/auth/login", json={
        "email": "MEMBER@example.com", "password": "secret1",
    })
    assert response.status_code == 200
    assert client.get("/api/auth/me").get_json()["user"]["email"] == user.email
    assert client.post("/api/auth/logout").get_json() == {"ok": True}
    assert client.get("/api/auth/me").status_code == 401
