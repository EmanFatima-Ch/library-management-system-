from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Book, User
from app.seed import SAMPLE_BOOKS, seed_defaults


class SeedConfig(TestConfig):
    TESTING = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = "seed-test"


def test_seed_defaults_and_idempotency():
    app = create_app(SeedConfig)
    with app.app_context():
        assert User.query.filter_by(email="admin@library.com").first() is not None
        assert User.query.filter_by(email="member@library.com").first() is not None
        assert Book.query.count() == len(SAMPLE_BOOKS)

        user_count = User.query.count()
        book_count = Book.query.count()
        seed_defaults()

        assert User.query.count() == user_count
        assert Book.query.count() == book_count
        db.session.remove()
