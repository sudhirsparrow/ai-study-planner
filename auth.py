"""
=============================================================
  FILE 2: backend/auth.py
  PURPOSE: Authentication — register / login / re-login / logout
=============================================================
  HOW PERSISTENT RE-LOGIN WORKS
  --------------------------------
  1. On register/login the server creates a random auth_token (UUID)
     and returns it to the browser alongside the short-lived JWT.
  2. The browser saves auth_token in localStorage as "auth_id".
  3. On every page load the frontend calls POST /api/auth/validate
     with the stored auth_id.  If valid → fresh JWT issued → user
     is silently logged in without re-entering credentials.
  4. Logout sets auth_token = NULL in DB, so validate fails next time.

  ROUTES
  ------
  POST /api/auth/register   – create account
  POST /api/auth/login      – credential login
  POST /api/auth/validate   – silent re-login with stored auth_id
  POST /api/auth/logout     – invalidate auth_id
  GET  /api/auth/me         – current user profile (JWT required)
=============================================================
"""

import uuid
import datetime
from flask import Blueprint, request, jsonify
from flask_bcrypt import Bcrypt
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity,
)
import database as db

auth_bp = Blueprint("auth", __name__)
bcrypt  = Bcrypt()


# ── helpers ────────────────────────────────────────────────────────────────────

def _user_by_email(email):
    return db.fetchone("SELECT * FROM users WHERE email=?", (email.lower().strip(),))

def _user_by_id(uid):
    return db.fetchone("SELECT * FROM users WHERE id=?", (uid,))

def _issue_tokens(user_id: int):
    """Create a new auth_token (persistent) and JWT (short-lived)."""
    auth_token = str(uuid.uuid4())
    jwt_token  = create_access_token(identity=str(user_id))
    db.execute("UPDATE users SET auth_token=? WHERE id=?", (auth_token, user_id))
    return auth_token, jwt_token


# ── register ───────────────────────────────────────────────────────────────────

@auth_bp.route("/register", methods=["POST"])
def register():
    data     = request.get_json(silent=True) or {}
    name     = (data.get("name")     or "").strip()
    email    = (data.get("email")    or "").strip().lower()
    password = (data.get("password") or "")

    if not name or not email or not password:
        return jsonify({"error": "name, email and password are required"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    if _user_by_email(email):
        return jsonify({"error": "Email already registered"}), 409

    hashed = bcrypt.generate_password_hash(password).decode()
    now    = datetime.datetime.utcnow().isoformat()
    uid    = db.execute(
        "INSERT INTO users (name,email,password,created_at,last_login) VALUES (?,?,?,?,?)",
        (name, email, hashed, now, now)
    )

    auth_token, jwt_token = _issue_tokens(uid)
    return jsonify({
        "message":   "Account created",
        "auth_id":   auth_token,   # <-- browser saves this
        "jwt":       jwt_token,
        "user":      {"id": uid, "name": name, "email": email},
    }), 201


# ── login ──────────────────────────────────────────────────────────────────────

@auth_bp.route("/login", methods=["POST"])
def login():
    data     = request.get_json(silent=True) or {}
    email    = (data.get("email")    or "").strip().lower()
    password = (data.get("password") or "")

    user = _user_by_email(email)
    if not user or not bcrypt.check_password_hash(user["password"], password):
        return jsonify({"error": "Invalid email or password"}), 401

    now = datetime.datetime.utcnow().isoformat()
    db.execute("UPDATE users SET last_login=? WHERE id=?", (now, user["id"]))

    auth_token, jwt_token = _issue_tokens(user["id"])
    return jsonify({
        "message":   "Logged in",
        "auth_id":   auth_token,
        "jwt":       jwt_token,
        "user":      {"id": user["id"], "name": user["name"], "email": user["email"]},
    }), 200


# ── silent re-login (validate stored auth_id) ──────────────────────────────────

@auth_bp.route("/validate", methods=["POST"])
def validate():
    """
    Called on every page load by the frontend.
    Sends stored auth_id → gets fresh JWT back if still valid.
    """
    data    = request.get_json(silent=True) or {}
    auth_id = (data.get("auth_id") or "").strip()

    if not auth_id:
        return jsonify({"valid": False}), 400

    user = db.fetchone("SELECT * FROM users WHERE auth_token=?", (auth_id,))
    if not user:
        return jsonify({"valid": False, "error": "Session expired, please log in again"}), 401

    jwt_token = create_access_token(identity=str(user["id"]))
    return jsonify({
        "valid": True,
        "jwt":   jwt_token,
        "user":  {"id": user["id"], "name": user["name"], "email": user["email"]},
    }), 200


# ── logout ─────────────────────────────────────────────────────────────────────

@auth_bp.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    uid = int(get_jwt_identity())
    db.execute("UPDATE users SET auth_token=NULL WHERE id=?", (uid,))
    return jsonify({"message": "Logged out"}), 200


# ── current user ───────────────────────────────────────────────────────────────

@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    uid  = int(get_jwt_identity())
    user = _user_by_id(uid)
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({
        "id":         user["id"],
        "name":       user["name"],
        "email":      user["email"],
        "created_at": user["created_at"],
        "last_login": user["last_login"],
    }), 200
