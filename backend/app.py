import os
import sys

BACKEND_DIR = os.path.abspath(os.path.dirname(__file__))

if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from models import db, User
from services.auth_utils import hash_password
from routes.analytics_routes import analytics_bp
from routes.auth_routes import auth_bp
from routes.document_routes import document_bp
from routes.record_routes import record_bp
from services.seed_service import seed_database


def create_app(config_override=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if config_override:
        app.config.update(config_override)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["PREVIEW_FOLDER"], exist_ok=True)

    origins = app.config.get("CORS_ORIGINS", ["*"])
    origins = [origin.strip() for origin in origins if origin.strip()]

    is_production = (
        os.environ.get("FLASK_ENV", "").lower() == "production"
    )

    if is_production and (not origins or "*" in origins):
        raise RuntimeError(
            "Set CORS_ORIGINS to your deployed frontend URL in production."
        )

    CORS(
        app,
        resources={r"/api/*": {"origins": origins}}
    )

    db.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(document_bp)
    app.register_blueprint(record_bp)
    app.register_blueprint(analytics_bp)

    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({
            "status": "ok",
            "service": "Intelligent Land Record Digitalization and Validation System"
        }), 200

    @app.errorhandler(413)
    def too_large(_err):
        return jsonify({
            "error": "Uploaded file exceeds maximum allowed server size."
        }), 413

    
    with app.app_context():
        db.create_all()

        if not app.config.get("TESTING"):
            if os.environ.get("FLASK_ENV", "").lower() == "production":
                username = os.environ.get("INITIAL_ADMIN_USERNAME", "").strip().lower()
                email = os.environ.get("INITIAL_ADMIN_EMAIL", "").strip().lower()
                password = os.environ.get("INITIAL_ADMIN_PASSWORD", "")
                name = os.environ.get("INITIAL_ADMIN_NAME", "System Administrator")

                if not username or not email or len(password) < 12:
                    raise RuntimeError("Please configure the initial admin credentials.")

                admin = User.query.filter_by(username=username).first()

                if not admin:
                    if User.query.filter_by(email=email).first():
                        raise RuntimeError("Admin email is already registered.")

                    admin = User(
                        full_name=name,
                        username=username,
                        email=email,
                        password_hash=hash_password(password),
                        role="admin",
                        department="Revenue & Land Records",
                        is_active=True
                    )
                    db.session.add(admin)
                    db.session.commit()

                elif admin.role != "admin":
                    raise RuntimeError("This username is already used by a non-admin account.")

            else:
                sample_dir = os.path.abspath(
                    os.path.join(BACKEND_DIR, "..", "sample_documents")
                )

                seed_database(
                    app.config["UPLOAD_FOLDER"],
                    app.config["PREVIEW_FOLDER"],
                    sample_dir
                )

    return app



if __name__ == "__main__":
    application = create_app()
    port = int(os.environ.get("PORT", 5000))
    application.run(host="127.0.0.1", port=port, debug=False)
