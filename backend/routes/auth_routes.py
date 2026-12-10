from datetime import datetime, timezone
import re
from flask import Blueprint, g, jsonify, request
from models import User, db
from services.auth_utils import (
    create_access_token,
    hash_password,
    role_required,
    token_required,
    verify_password,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth_bp.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    username = (data.get("username") or "").strip().lower()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    department = (data.get("department") or "District Digitization Cell").strip()

    if len(full_name) < 3:
        return jsonify({"error": "Full name must be at least 3 characters."}), 400
    if not re.match(r"^[a-z0-9_.-]{3,30}$", username):
        return jsonify({"error": "Username must be 3-30 characters (lowercase letters, numbers, _, ., -)."}), 400
    if not EMAIL_RE.match(email):
        return jsonify({"error": "Please provide a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long."}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username is already taken."}), 409
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists."}), 409

    # Self-registration creates a Data Entry Operator by default for RBAC safety
    user = User(
        full_name=full_name,
        username=username,
        email=email,
        password_hash=hash_password(password),
        role="operator",
        department=department,
        is_active=True,
    )
    db.session.add(user)
    db.session.commit()

    token = create_access_token(user)
    return jsonify({"message": "Registration successful.", "token": token, "user": user.to_dict()}), 201


@auth_bp.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    identifier = (data.get("identifier") or data.get("username") or data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not identifier or not password:
        return jsonify({"error": "Username/email and password are required."}), 400

    user = User.query.filter((User.username == identifier) | (User.email == identifier)).first()
    if not user or not verify_password(password, user.password_hash):
        return jsonify({"error": "Invalid credentials. Please check your username/email and password."}), 401
    if not user.is_active:
        return jsonify({"error": "Your account has been deactivated. Contact an administrator."}), 403

    user.last_login = datetime.now(timezone.utc)
    db.session.commit()

    token = create_access_token(user)
    return jsonify({"message": "Login successful.", "token": token, "user": user.to_dict()}), 200


@auth_bp.route("/auth/logout", methods=["POST"])
@token_required
def logout():
    return jsonify({"message": "Logged out successfully."}), 200


@auth_bp.route("/auth/me", methods=["GET"])
@token_required
def me():
    return jsonify({"user": g.current_user.to_dict()}), 200


@auth_bp.route("/users", methods=["GET"])
@role_required("admin")
def list_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({"users": [u.to_dict() for u in users]}), 200


@auth_bp.route("/users", methods=["POST"])
@role_required("admin")
def create_user():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    username = (data.get("username") or "").strip().lower()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    role = (data.get("role") or "operator").strip().lower()
    department = (data.get("department") or "Revenue & Land Records").strip()

    if len(full_name) < 3:
        return jsonify({"error": "Full name must be at least 3 characters."}), 400
    if not re.match(r"^[a-z0-9_.-]{3,30}$", username):
        return jsonify({"error": "Invalid username format."}), 400
    if not EMAIL_RE.match(email):
        return jsonify({"error": "Invalid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400
    if role not in {"admin", "operator"}:
        return jsonify({"error": "Role must be 'admin' or 'operator'."}), 400
    if User.query.filter((User.username == username) | (User.email == email)).first():
        return jsonify({"error": "Username or email already exists."}), 409

    user = User(
        full_name=full_name,
        username=username,
        email=email,
        password_hash=hash_password(password),
        role=role,
        department=department,
        is_active=True,
    )
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "User created successfully.", "user": user.to_dict()}), 201


@auth_bp.route("/users/<int:user_id>", methods=["PATCH"])
@role_required("admin")
def update_user(user_id):
    user = User.query.get_or_404(user_id)
    data = request.get_json(silent=True) or {}

    if "role" in data:
        new_role = str(data["role"]).strip().lower()
        if new_role not in {"admin", "operator"}:
            return jsonify({"error": "Role must be 'admin' or 'operator'."}), 400
        if user.id == g.current_user.id and new_role != "admin":
            return jsonify({"error": "You cannot demote your own active administrator account."}), 400
        user.role = new_role

    if "is_active" in data:
        is_active = bool(data["is_active"])
        if user.id == g.current_user.id and not is_active:
            return jsonify({"error": "You cannot deactivate your own active account."}), 400
        user.is_active = is_active

    if "full_name" in data and str(data["full_name"]).strip():
        user.full_name = str(data["full_name"]).strip()
    if "department" in data and str(data["department"]).strip():
        user.department = str(data["department"]).strip()

    db.session.commit()
    return jsonify({"message": "User updated successfully.", "user": user.to_dict()}), 200


@auth_bp.route("/users/<int:user_id>", methods=["DELETE"])
@role_required("admin")
def delete_user(user_id):
    if user_id == g.current_user.id:
        return jsonify({"error": "You cannot delete your own account."}), 400
    user = User.query.get_or_404(user_id)
    if user.documents:
        return jsonify({"error": "Cannot delete user with uploaded documents. Deactivate the account instead."}), 400
    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": "User deleted."}), 200
