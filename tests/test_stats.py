from app.extensions import db


def test_stats_requires_admin(client, member, admin):
    assert client.get("/api/stats").status_code == 401
    client.post("/api/auth/login", json={"email": member.email, "password": "secret1"})
    assert client.get("/api/stats").status_code == 403
    client.post("/api/auth/logout")
    client.post("/api/auth/login", json={"email": admin.email, "password": "secret1"})
    assert client.get("/api/stats").status_code == 200


def test_stats_counts(admin_client, member, admin, book_factory, loan_factory):
    book = book_factory(copies=2)
    loan_factory(member, book)
    book.available_copies -= 1
    db.session.commit()
    response = admin_client.get("/api/stats")
    assert response.status_code == 200
    data = response.get_json()
    assert data["titles"] == 1
    assert data["total_users"] == 2
    assert data["active_users"] == 2
    assert data["total_books"] == 2
    assert data["available_books"] == 1
    assert data["total_loans"] == 1
    assert data["active_loans"] == 1
