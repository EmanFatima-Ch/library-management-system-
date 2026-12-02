def test_register_borrow_return_end_to_end(client, admin):
    registered = client.post("/api/auth/register", json={
        "name": "API Member",
        "email": "api.member@example.com",
        "password": "secret1",
    })
    assert registered.status_code == 201

    client.post("/api/auth/logout")
    assert client.post("/api/auth/login", json={"email": admin.email, "password": "secret1"}).status_code == 200
    created = client.post("/api/books", json={
        "title": "API Book", "author": "API Author", "isbn": "API-1", "total_copies": 1,
    })
    assert created.status_code == 201
    book_id = created.get_json()["book"]["id"]

    client.post("/api/auth/logout")
    logged_in = client.post("/api/auth/login", json={
        "email": "api.member@example.com", "password": "secret1",
    })
    assert logged_in.status_code == 200
    borrowed = client.post("/api/loans", json={"book_id": book_id})
    assert borrowed.status_code == 201
    loan_id = borrowed.get_json()["loan"]["id"]
    assert client.post("/api/loans", json={"book_id": book_id}).status_code == 409
    returned = client.patch(f"/api/loans/{loan_id}/return")
    assert returned.status_code == 200
    assert returned.get_json()["loan"]["status"] == "returned"


def test_error_response_matrix(client, member_client):
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/books", json={}).status_code == 401
    client.post("/api/auth/login", json={"email": "member@example.com", "password": "secret1"})
    assert member_client.get("/api/users").status_code == 403
    assert member_client.get("/api/loans/999999").status_code == 404
