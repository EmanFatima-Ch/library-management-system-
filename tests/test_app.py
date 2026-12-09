from pathlib import Path

from app import create_app
from app.config import Config, TestConfig
from app.extensions import db


APP_SOURCE = (Path(__file__).resolve().parents[1] / "frontend" / "js" / "app.js").read_text(encoding="utf-8")


class IsolatedConfig(TestConfig):
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    TESTING = True


def test_app_factory_uses_test_config_and_database(app):
    assert app.config["TESTING"] is True
    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///:memory:"
    assert db.session is not None


def test_default_config_library_boundaries():
    assert Config.LOAN_DAYS == 14
    assert Config.FINE_PER_DAY == 10
    assert Config.MAX_ACTIVE_LOANS == 5


def test_app_factory_registers_blueprints(app):
    names = set(app.blueprints)
    assert {"auth", "books", "loans", "users", "stats"} <= names


def test_api_unknown_route_returns_json_404(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.get_json()["error"] == "Not found."


def test_confirm_action_popup_function():
    assert "function confirmAction(title, message, confirmText = \"Confirm\", danger = false)" in APP_SOURCE
    assert '$("#confirmCancel", confirmModal).onclick = () => finish(false)' in APP_SOURCE
    assert '$("#confirmAccept", confirmModal).onclick = () => finish(true)' in APP_SOURCE
    assert "confirmModal.close();" in APP_SOURCE
    assert "confirmModal.showModal();" in APP_SOURCE


def test_toast_popup_function():
    assert "function toast(msg)" in APP_SOURCE
    assert 't.textContent = msg;' in APP_SOURCE
    assert 't.classList.add("show");' in APP_SOURCE
    assert 'clearTimeout(toast.timer);' in APP_SOURCE
    assert 't.classList.remove("show")' in APP_SOURCE
