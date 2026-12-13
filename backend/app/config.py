import os

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    DEBUG = os.environ.get("DEBUG", "False").lower() in ("true", "1", "t")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(ROOT_DIR, "database", "library.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    INITIAL_ADMIN_EMAIL = os.environ.get("INITIAL_ADMIN_EMAIL")
    INITIAL_ADMIN_PASSWORD = os.environ.get("INITIAL_ADMIN_PASSWORD")

    # Library rules
    LOAN_DAYS = 14          # how long a book can be kept
    FINE_PER_DAY = 10       # fine per overdue day (currency units)
    MAX_ACTIVE_LOANS = 5    # per member


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    INITIAL_ADMIN_EMAIL = None
    INITIAL_ADMIN_PASSWORD = None
