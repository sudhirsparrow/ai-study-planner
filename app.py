"""
=============================================================
  FILE 5: backend/app.py
  PURPOSE: Flask application entry point
           Registers all blueprints, configures JWT + CORS,
           initialises the database on first run.
=============================================================
  START THE SERVER
  ----------------
  pip install flask flask-cors flask-bcrypt flask-jwt-extended anthropic python-dotenv
  python app.py

  ENV VARS (put in .env or export manually)
  ------------------------------------------
  ANTHROPIC_API_KEY   your Anthropic API key
  JWT_SECRET_KEY      any long random string (default provided for dev)
  PORT                port to listen on (default 5000)
=============================================================
"""

import os
from flask import Flask, send_from_directory, redirect
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_bcrypt import Bcrypt
from dotenv import load_dotenv

import database as db
from auth    import auth_bp, bcrypt
from plans   import plans_bp
from ai_chat import ai_bp

load_dotenv()

# ── app setup ─────────────────────────────────────────────────────────────────

app = Flask(__name__)

app.config["JWT_SECRET_KEY"]        = os.environ.get("JWT_SECRET_KEY", "dev-secret-change-in-production-xyz789")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = False   # token doesn't expire (auth_token rotation handles security)

CORS(app, resources={r"/api/*": {"origins": "*"}})   # allow any origin in dev
JWTManager(app)
bcrypt.init_app(app)

# ── blueprints ────────────────────────────────────────────────────────────────

app.register_blueprint(auth_bp,  url_prefix="/api/auth")
app.register_blueprint(plans_bp, url_prefix="/api")
app.register_blueprint(ai_bp,    url_prefix="/api/ai")

# ── init db on startup ────────────────────────────────────────────────────────

with app.app_context():
    db.init_db()

# ── health check ──────────────────────────────────────────────────────────────

@app.route("/api/health")
def health():
    return {"status": "ok", "server": "StudyBuddy API v1"}


# Serve simple frontend pages from repository root for convenience in dev
@app.route("/")
def index():
  root = os.path.dirname(__file__)
  index_file = os.path.join(root, "login.html")
  if os.path.exists(index_file):
    return send_from_directory(root, "login.html")
  return redirect("/api/health")


@app.route("/login.html")
def login_html():
  root = os.path.dirname(__file__)
  return send_from_directory(root, "login.html")


# Serve other frontend files used by the pages (dev convenience)
@app.route('/api.js')
def serve_api_js():
  root = os.path.dirname(__file__)
  return send_from_directory(root, 'api.js')

@app.route('/dashboard.html')
def serve_dashboard():
  root = os.path.dirname(__file__)
  return send_from_directory(root, 'dashboard.html')

@app.route('/plans.html')
def serve_plans():
  root = os.path.dirname(__file__)
  return send_from_directory(root, 'plans.html')

@app.route('/ai_chat.html')
def serve_ai_chat():
  root = os.path.dirname(__file__)
  return send_from_directory(root, 'ai_chat.html')

@app.route('/sessions.html')
def serve_sessions():
  root = os.path.dirname(__file__)
  return send_from_directory(root, 'sessions.html')

@app.route('/profile.html')
def serve_profile():
  root = os.path.dirname(__file__)
  return send_from_directory(root, 'profile.html')


# ── run ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\n🚀  StudyBuddy API running on http://localhost:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=True)
