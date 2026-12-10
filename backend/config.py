import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Local storage by default; Render will use its persistent disk.
DATA_DIR = os.environ.get("DATA_DIR", BASE_DIR)

DATABASE_DIR = os.path.join(DATA_DIR, "database")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
PREVIEW_DIR = os.path.join(UPLOAD_DIR, "previews")

os.makedirs(DATABASE_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)

# Database configuration
DATABASE_URL = os.environ.get("DATABASE_URL")

if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgres://", "postgresql://", 1
    )

# Keep SQLite for local development.
if not DATABASE_URL:
    DATABASE_URL = f"sqlite:///{os.path.join(DATABASE_DIR, 'land_records.db')}"

# Security configuration
SECRET_KEY = os.environ.get("SECRET_KEY")
JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY")

IS_PRODUCTION = os.environ.get("FLASK_ENV", "").lower() == "production"

if IS_PRODUCTION and (not SECRET_KEY or not JWT_SECRET_KEY):
    raise RuntimeError(
        "SECRET_KEY and JWT_SECRET_KEY must be configured in production."
    )


class Config:
    SECRET_KEY = SECRET_KEY or "local-development-secret-key"
    JWT_SECRET_KEY = JWT_SECRET_KEY or "local-development-jwt-secret"
    JWT_EXPIRATION_HOURS = 24

    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = UPLOAD_DIR
    PREVIEW_FOLDER = PREVIEW_DIR

    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS = {"pdf", "jpg", "jpeg", "png"}

    # Used when configuring CORS in app.py
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*").split(",")
