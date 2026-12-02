from flask import jsonify

from app.utils import admin_required, current_user, login_required


def test_current_user_requires_active_session(app, member):
    from flask import session
    with app.test_request_context():
        assert current_user() is None
        session["user_id"] = member.id
        assert current_user() == member
        member.is_active = False
        from app.extensions import db
        db.session.commit()
        assert current_user() is None


def test_login_required_unauthorized_and_authorized(app, member):
    @login_required
    def protected():
        return jsonify(ok=True)

    with app.test_request_context():
        response = app.make_response(protected())
        assert response.status_code == 401
        from flask import session
        session["user_id"] = member.id
        response = app.make_response(protected())
        assert response.get_json() == {"ok": True}


def test_admin_required_role_guards(app, member, admin):
    @admin_required
    def protected():
        return jsonify(ok=True)

    with app.test_request_context():
        from flask import session
        response = app.make_response(protected())
        assert response.status_code == 401
        session["user_id"] = member.id
        response = app.make_response(protected())
        assert response.status_code == 403
        session["user_id"] = admin.id
        response = app.make_response(protected())
        assert response.get_json() == {"ok": True}
