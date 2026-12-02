from app import create_app
from app.config import TestConfig
from app.models import Book, Loan, User


class SeedConfig(TestConfig):
    TESTING = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = "seed-test"


class AdminBootstrapConfig(SeedConfig):
    INITIAL_ADMIN_EMAIL = "admin@example.com"
    INITIAL_ADMIN_PASSWORD = "bootstrap-test-password"


def test_app_startup_creates_empty_database():
    app = create_app(SeedConfig)
    with app.app_context():
        assert User.query.count() == 0
        assert Book.query.count() == 0
        assert Loan.query.count() == 0


def test_admin_bootstrap_creates_only_configured_admin():
    app = create_app(AdminBootstrapConfig)
    with app.app_context():
        users = User.query.all()
        assert len(users) == 1
        assert users[0].email == "admin@example.com"
        assert users[0].role == "admin"
        assert users[0].check_password("bootstrap-test-password")
        assert Book.query.count() == 0
        assert Loan.query.count() == 0
