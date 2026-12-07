import os

from flask import Flask, jsonify, send_from_directory

from .config import Config
from .extensions import db

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))


def create_app(config=Config):
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config)
    db.init_app(app)

    from .routes import auth, books, loans, stats, users

    for module in (auth, books, loans, users, stats):
        app.register_blueprint(module.bp)

    @app.errorhandler(404)
    def not_found(_):
        return jsonify(error="Not found."), 404

    @app.errorhandler(500)
    def server_error(_):
        return jsonify(error="Something went wrong on the server."), 500

    # Serve the frontend (single-page app) from the same origin as the API.
    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def frontend(path):
        if path.startswith("api/"):
            return jsonify(error="Not found."), 404
        if path and os.path.isfile(os.path.join(FRONTEND_DIR, path)):
            return send_from_directory(FRONTEND_DIR, path)
        return send_from_directory(FRONTEND_DIR, "index.html")

    with app.app_context():
        os.makedirs(os.path.join(os.path.dirname(FRONTEND_DIR), "database"), exist_ok=True)
        db.create_all()
        admin_email = (app.config.get("INITIAL_ADMIN_EMAIL") or "").strip().lower()
        admin_password = app.config.get("INITIAL_ADMIN_PASSWORD")
        if bool(admin_email) != bool(admin_password):
            raise ValueError(
                "Set both INITIAL_ADMIN_EMAIL and INITIAL_ADMIN_PASSWORD to bootstrap an administrator."
            )
        if admin_email:
            from .models import User

            admin = User.query.filter_by(email=admin_email).first()
            if admin is None:
                admin = User(name="Administrator", email=admin_email, role="admin")
                admin.set_password(admin_password)
                db.session.add(admin)
                db.session.commit()
            elif admin.role != "admin":
                raise ValueError(
                    "INITIAL_ADMIN_EMAIL already belongs to a non-administrator account."
                )

    return app
