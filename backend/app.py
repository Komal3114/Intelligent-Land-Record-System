import os
import sys

# Ensure backend directory is on sys.path regardless of working directory
BACKEND_DIR = os.path.abspath(os.path.dirname(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from models import db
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

    CORS(app, resources={r"/api/*": {"origins": "*"}})
    db.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(document_bp)
    app.register_blueprint(record_bp)
    app.register_blueprint(analytics_bp)

    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "service": "Intelligent Land Record Digitalization and Validation System"}), 200

    @app.errorhandler(413)
    def too_large(_err):
        return jsonify({"error": "Uploaded file exceeds maximum allowed server size."}), 413

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            sample_dir = os.path.abspath(os.path.join(BACKEND_DIR, "..", "sample_documents"))
            seed_database(app.config["UPLOAD_FOLDER"], app.config["PREVIEW_FOLDER"], sample_dir)

    return app


if __name__ == "__main__":
    application = create_app()
    port = int(os.environ.get("PORT", 5000))
    application.run(host="127.0.0.1", port=port, debug=False)
