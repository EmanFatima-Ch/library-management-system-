from datetime import timedelta

from app.models import utcnow


def test_loans_require_login_and_member_role(app, member_client, book_factory, user_factory):
    book = book_factory()
    unauthenticated_client = app.test_client()
    assert unauthenticated_client.get("/api/loans").status_code == 401
    assert unauthenticated_client.get("/api/loans/mine").status_code == 401
    assert unauthenticated_client.post("/api/loans", json={"book_id": book.id}).status_code == 401
    assert member_client.post("/api/loans", json={}).status_code == 400
    assert member_client.post("/api/loans", json={"book_id": 999999}).status_code == 404
    other = user_factory(name="Other", email="other@example.com")
    assert member_client.post("/api/loans", json={
        "book_id": book.id, "user_id": other.id,
    }).status_code == 403


def test_my_loans_returns_empty_list_for_member(member_client):
    response = member_client.get("/api/loans/mine")
    assert response.status_code == 200
    assert response.get_json() == {"loans": []}


def test_my_loans_only_returns_current_users_loans(
    member_client, member, user_factory, book_factory, loan_factory
):
    own_loan = loan_factory(member, book_factory(title="My book"))
    other = user_factory(name="Other", email="other@example.com")
    loan_factory(other, book_factory(title="Other book"))

    response = member_client.get("/api/loans/mine")
    assert response.status_code == 200
    loans = response.get_json()["loans"]
    assert [loan["id"] for loan in loans] == [own_loan.id]


def test_duplicate_guard_copy_limit_and_return(member_client, book_factory):
    book = book_factory(copies=1)
    first = member_client.post("/api/loans", json={"book_id": book.id})
    assert first.status_code == 201
    assert first.get_json()["loan"]["status"] == "active"
    assert member_client.post("/api/loans", json={"book_id": book.id}).status_code == 409

    loan_id = first.get_json()["loan"]["id"]
    returned = member_client.patch(f"/api/loans/{loan_id}/return")
    assert returned.status_code == 200
    assert returned.get_json()["loan"]["status"] == "returned"
    assert member_client.patch(f"/api/loans/{loan_id}/return").status_code == 409
    assert member_client.patch("/api/loans/999999/return").status_code == 404


def test_active_loan_limit(app, member_client, book_factory):
    app.config["MAX_ACTIVE_LOANS"] = 1
    first = book_factory(title="First", copies=1)
    second = book_factory(title="Second", copies=1)
    assert member_client.post("/api/loans", json={"book_id": first.id}).status_code == 201
    assert member_client.post("/api/loans", json={"book_id": second.id}).status_code == 409


def test_member_cannot_view_or_return_another_users_loan(member_client, user_factory, book_factory, loan_factory):
    other = user_factory(name="Other", email="other@example.com")
    book = book_factory()
    loan = loan_factory(other, book)
    assert member_client.get(f"/api/loans/{loan.id}").status_code == 403
    assert member_client.patch(f"/api/loans/{loan.id}/return").status_code == 403


def test_overdue_fine_and_status(member_client, member, book_factory, loan_factory):
    book = book_factory(copies=1)
    loan = loan_factory(member, book, due_date=utcnow() - timedelta(days=3))
    response = member_client.patch(f"/api/loans/{loan.id}/return")
    assert response.status_code == 200
    assert response.get_json()["loan"]["fine"] == 30
    assert response.get_json()["loan"]["status"] == "returned"
