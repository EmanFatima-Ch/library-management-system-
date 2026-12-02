import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Book, Loan, User, utcnow


class DemoDisabledTestConfig(TestConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = "pytest-secret"
    LOAN_DAYS = 14
    FINE_PER_DAY = 10
    MAX_ACTIVE_LOANS = 5


@pytest.fixture()
def app():
    application = create_app(DemoDisabledTestConfig)
    with application.app_context():
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def member(user_factory):
    return user_factory(name="Member", email="member@example.com")


@pytest.fixture()
def admin(user_factory):
    return user_factory(name="Admin", email="admin@example.com", role="admin")


@pytest.fixture()
def member_client(client, member):
    client.post("/api/auth/login", json={"email": member.email, "password": "secret1"})
    return client


@pytest.fixture()
def admin_client(client, admin):
    client.post("/api/auth/login", json={"email": admin.email, "password": "secret1"})
    return client


@pytest.fixture()
def user_factory(app):
    def make_user(name="Test User", email=None, role="member", password="secret1", active=True):
        email = email or f"{name.lower().replace(' ', '.')}@example.com"
        user = User(name=name, email=email, role=role, is_active=active)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user
    return make_user


@pytest.fixture()
def book_factory(app):
    def make_book(title="Test Book", author="Test Author", isbn=None, copies=2, category="Testing"):
        book = Book(
            title=title,
            author=author,
            isbn=isbn,
            category=category,
            total_copies=copies,
            available_copies=copies,
        )
        db.session.add(book)
        db.session.commit()
        return book
    return make_book


@pytest.fixture()
def loan_factory(app):
    def make_loan(user, book, due_date=None, returned_at=None, fine=0):
        from datetime import timedelta

        due_date = due_date or (utcnow() + timedelta(days=14))
        loan = Loan(
            user_id=user.id,
            book_id=book.id,
            due_date=due_date,
            returned_at=returned_at,
            fine=fine,
        )
        db.session.add(loan)
        db.session.commit()
        return loan
    return make_loan


def login(client, user):
    return client.post("/api/auth/login", json={"email": user.email, "password": "secret1"})
