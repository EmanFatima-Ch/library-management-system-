from datetime import timedelta

from app.models import Loan, utcnow


def test_user_password_hash_and_verification(app, user_factory):
    user = user_factory(password="secret123")
    assert user.password_hash != "secret123"
    assert user.check_password("secret123")
    assert not user.check_password("wrong")


def test_user_to_dict(app, user_factory):
    user = user_factory(name="Ada Lovelace", email="ada@example.com", role="admin")
    data = user.to_dict()
    assert data["name"] == "Ada Lovelace"
    assert data["email"] == "ada@example.com"
    assert data["role"] == "admin"
    assert data["is_active"] is True


def test_book_inventory_fields(app, book_factory):
    book = book_factory(copies=3)
    assert book.total_copies == 3
    assert book.available_copies == 3
    assert book.to_dict()["title"] == "Test Book"


def test_loan_due_date_uses_configured_length(app):
    due = Loan.new_due_date()
    assert due >= utcnow() + timedelta(days=13, hours=23)
    assert due <= utcnow() + timedelta(days=14, minutes=1)


def test_loan_overdue_days_boundary(app, loan_factory, user_factory, book_factory):
    user = user_factory()
    book = book_factory()
    now = utcnow()
    before_due = loan_factory(user, book, due_date=now + timedelta(days=1))
    assert before_due.overdue_days == 0
    overdue = loan_factory(
        user,
        book_factory(title="Overdue"),
        due_date=now - timedelta(days=3, hours=1),
    )
    assert overdue.overdue_days == 3
    assert overdue.status == "overdue"


def test_returned_loan_uses_stored_fine(app, loan_factory, user_factory, book_factory):
    user = user_factory()
    returned_at = utcnow()
    loan = loan_factory(
        user,
        book_factory(),
        due_date=returned_at - timedelta(days=2),
        returned_at=returned_at,
        fine=20,
    )
    assert loan.overdue_days == 2
    assert loan.current_fine == 20
    assert loan.status == "returned"


def test_current_fine_uses_overdue_days(app, loan_factory, user_factory, book_factory):
    user = user_factory()
    loan = loan_factory(
        user,
        book_factory(),
        due_date=utcnow() - timedelta(days=4),
    )
    assert loan.current_fine == 40
