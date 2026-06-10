"""
=============================================================
  FILE 4: backend/ai_chat.py
  PURPOSE: Real Claude AI chat — streams study-focused replies,
           saves conversation history per user in the database.
=============================================================
  HOW IT WORKS
  ------------
  - Uses the Anthropic Python SDK to call claude-sonnet-4-20250514
  - Full conversation history loaded from DB → sent to API each time
    so Claude remembers what was said earlier in the session
  - System prompt makes Claude act as a study tutor / planner
  - All messages (user + assistant) saved to ai_messages table

  ROUTES
  ------
  GET  /api/ai/history          load past messages for this user
  POST /api/ai/chat             send a message, get AI reply
  POST /api/ai/clear            clear chat history for user
=============================================================
"""

import os
import anthropic
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import database as db

ai_bp   = Blueprint("ai", __name__)


def _get_client():
    """Create and return an Anthropic client, or None on failure.

    Delayed creation avoids failing app startup when the Anthropic
    SDK cannot be initialised in the current environment.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    try:
        return anthropic.Anthropic(api_key=api_key)
    except Exception:
        return None

SYSTEM_PROMPT = """You are StudyBuddy, an expert AI study tutor and planner. You help students:
- Create realistic study plans and schedules
- Break down complex subjects into manageable chunks  
- Explain difficult concepts in simple, clear language
- Suggest effective study techniques (Pomodoro, spaced repetition, active recall, etc.)
- Keep students motivated and on track
- Answer subject questions across maths, science, languages, history, and more

Be warm, encouraging, and conversational — like a knowledgeable friend, not a textbook.
Keep answers focused and practical. When a student shares their subject or exam, tailor advice to it.
If they seem stressed, acknowledge it empathetically before jumping into tips."""


def _load_history(user_id: int, limit: int = 20) -> list[dict]:
    """Load the last N messages from DB and format them for Anthropic API."""
    rows = db.fetchall(
        "SELECT role, content FROM ai_messages WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
        (user_id, limit)
    )
    # rows are newest-first, so reverse them
    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]


def _save_message(user_id: int, role: str, content: str):
    db.execute(
        "INSERT INTO ai_messages (user_id, role, content) VALUES (?,?,?)",
        (user_id, role, content)
    )


# ── get history ───────────────────────────────────────────────────────────────

@ai_bp.route("/history", methods=["GET"])
@jwt_required()
def get_history():
    uid  = int(get_jwt_identity())
    rows = db.fetchall(
        "SELECT id, role, content, created_at FROM ai_messages WHERE user_id=? ORDER BY created_at ASC",
        (uid,)
    )
    return jsonify(rows), 200


# ── chat ──────────────────────────────────────────────────────────────────────

@ai_bp.route("/chat", methods=["POST"])
@jwt_required()
def chat():
    uid  = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    user_msg = (data.get("message") or "").strip()

    if not user_msg:
        return jsonify({"error": "message is required"}), 400

    # Save user message
    _save_message(uid, "user", user_msg)

    # Build message history for API
    history  = _load_history(uid, limit=30)

    client = _get_client()
    if not client:
        return jsonify({"error": "AI client unavailable. Check ANTHROPIC_API_KEY and package compatibility."}), 502

    try:
        response = client.messages.create(
            model      = "claude-sonnet-4-20250514",
            max_tokens = 1024,
            system     = SYSTEM_PROMPT,
            messages   = history,
        )
        reply = response.content[0].text
    except anthropic.APIError as e:
        return jsonify({"error": f"AI service error: {str(e)}"}), 502
    except Exception as e:
        return jsonify({"error": f"Unexpected error: {str(e)}"}), 500

    # Save AI reply
    _save_message(uid, "assistant", reply)

    return jsonify({
        "reply":   reply,
        "user_msg": user_msg,
    }), 200


# ── clear history ─────────────────────────────────────────────────────────────

@ai_bp.route("/clear", methods=["POST"])
@jwt_required()
def clear_history():
    uid = int(get_jwt_identity())
    db.execute("DELETE FROM ai_messages WHERE user_id=?", (uid,))
    return jsonify({"message": "Chat history cleared"}), 200
