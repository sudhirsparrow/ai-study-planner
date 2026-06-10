"""
=============================================================
  FILE 3: backend/plans.py
  PURPOSE: Study plans, tasks, study sessions, dashboard stats
=============================================================
  ROUTES
  ------
  GET    /api/plans                     list all user's plans
  POST   /api/plans                     create plan
  GET    /api/plans/<id>                get plan + its tasks
  PUT    /api/plans/<id>                update plan
  DELETE /api/plans/<id>                delete plan + tasks

  POST   /api/plans/<id>/tasks          add task to plan
  PUT    /api/tasks/<id>                update task (status/priority)
  DELETE /api/tasks/<id>                delete task

  GET    /api/sessions                  list study sessions
  POST   /api/sessions                  log a study session

  GET    /api/stats                     dashboard numbers
=============================================================
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import database as db

plans_bp = Blueprint("plans", __name__)


# ── ownership guards ───────────────────────────────────────────────────────────

def _own_plan(plan_id, user_id):
    return db.fetchone(
        "SELECT id FROM study_plans WHERE id=? AND user_id=?", (plan_id, user_id)
    )

def _own_task(task_id, user_id):
    return db.fetchone(
        "SELECT id FROM tasks WHERE id=? AND user_id=?", (task_id, user_id)
    )


# ══════════════════════════════════════════════════════════════════════════════
#  STUDY PLANS
# ══════════════════════════════════════════════════════════════════════════════

@plans_bp.route("/plans", methods=["GET"])
@jwt_required()
def list_plans():
    uid  = int(get_jwt_identity())
    rows = db.fetchall(
        "SELECT * FROM study_plans WHERE user_id=? ORDER BY created_at DESC", (uid,)
    )
    return jsonify(rows), 200


@plans_bp.route("/plans", methods=["POST"])
@jwt_required()
def create_plan():
    uid  = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}

    title   = (data.get("title")   or "").strip()
    subject = (data.get("subject") or "").strip()
    if not title or not subject:
        return jsonify({"error": "title and subject are required"}), 400

    pid = db.execute(
        "INSERT INTO study_plans (user_id,title,subject,goal,exam_date,total_hours) VALUES (?,?,?,?,?,?)",
        (uid, title, subject, data.get("goal",""), data.get("exam_date",""), data.get("total_hours",0))
    )
    plan = db.fetchone("SELECT * FROM study_plans WHERE id=?", (pid,))
    return jsonify(plan), 201


@plans_bp.route("/plans/<int:pid>", methods=["GET"])
@jwt_required()
def get_plan(pid):
    uid = int(get_jwt_identity())
    if not _own_plan(pid, uid):
        return jsonify({"error": "Not found"}), 404
    plan  = db.fetchone("SELECT * FROM study_plans WHERE id=?", (pid,))
    tasks = db.fetchall("SELECT * FROM tasks WHERE plan_id=? ORDER BY due_date ASC", (pid,))
    plan["tasks"] = tasks
    return jsonify(plan), 200


@plans_bp.route("/plans/<int:pid>", methods=["PUT"])
@jwt_required()
def update_plan(pid):
    uid = int(get_jwt_identity())
    if not _own_plan(pid, uid):
        return jsonify({"error": "Not found"}), 404

    data    = request.get_json(silent=True) or {}
    allowed = ["title","subject","goal","exam_date","total_hours","status"]
    fields  = {k: v for k, v in data.items() if k in allowed}
    if not fields:
        return jsonify({"error": "Nothing to update"}), 400

    sets   = ", ".join(f"{k}=?" for k in fields)
    values = list(fields.values()) + [pid]
    db.execute(f"UPDATE study_plans SET {sets} WHERE id=?", values)
    return jsonify(db.fetchone("SELECT * FROM study_plans WHERE id=?", (pid,))), 200


@plans_bp.route("/plans/<int:pid>", methods=["DELETE"])
@jwt_required()
def delete_plan(pid):
    uid = int(get_jwt_identity())
    if not _own_plan(pid, uid):
        return jsonify({"error": "Not found"}), 404
    db.execute("DELETE FROM tasks WHERE plan_id=?", (pid,))
    db.execute("DELETE FROM study_plans WHERE id=?", (pid,))
    return jsonify({"message": "Plan deleted"}), 200


# ══════════════════════════════════════════════════════════════════════════════
#  TASKS
# ══════════════════════════════════════════════════════════════════════════════

@plans_bp.route("/plans/<int:pid>/tasks", methods=["POST"])
@jwt_required()
def add_task(pid):
    uid = int(get_jwt_identity())
    if not _own_plan(pid, uid):
        return jsonify({"error": "Plan not found"}), 404

    data  = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "title is required"}), 400

    tid = db.execute(
        "INSERT INTO tasks (plan_id,user_id,title,description,due_date,priority) VALUES (?,?,?,?,?,?)",
        (pid, uid, title, data.get("description",""), data.get("due_date",""), data.get("priority","medium"))
    )
    return jsonify(db.fetchone("SELECT * FROM tasks WHERE id=?", (tid,))), 201


@plans_bp.route("/tasks/<int:tid>", methods=["PUT"])
@jwt_required()
def update_task(tid):
    uid = int(get_jwt_identity())
    if not _own_task(tid, uid):
        return jsonify({"error": "Not found"}), 404

    data    = request.get_json(silent=True) or {}
    allowed = ["title","description","due_date","priority","status"]
    fields  = {k: v for k, v in data.items() if k in allowed}
    if not fields:
        return jsonify({"error": "Nothing to update"}), 400

    sets   = ", ".join(f"{k}=?" for k in fields)
    values = list(fields.values()) + [tid]
    db.execute(f"UPDATE tasks SET {sets} WHERE id=?", values)
    return jsonify(db.fetchone("SELECT * FROM tasks WHERE id=?", (tid,))), 200


@plans_bp.route("/tasks/<int:tid>", methods=["DELETE"])
@jwt_required()
def delete_task(tid):
    uid = int(get_jwt_identity())
    if not _own_task(tid, uid):
        return jsonify({"error": "Not found"}), 404
    db.execute("DELETE FROM tasks WHERE id=?", (tid,))
    return jsonify({"message": "Task deleted"}), 200


# ══════════════════════════════════════════════════════════════════════════════
#  STUDY SESSIONS
# ══════════════════════════════════════════════════════════════════════════════

@plans_bp.route("/sessions", methods=["GET"])
@jwt_required()
def list_sessions():
    uid  = int(get_jwt_identity())
    rows = db.fetchall(
        "SELECT * FROM study_sessions WHERE user_id=? ORDER BY date DESC LIMIT 30", (uid,)
    )
    return jsonify(rows), 200


@plans_bp.route("/sessions", methods=["POST"])
@jwt_required()
def log_session():
    uid  = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}

    subject  = (data.get("subject")  or "").strip()
    duration = data.get("duration")
    if not subject or not duration:
        return jsonify({"error": "subject and duration (minutes) are required"}), 400

    sid = db.execute(
        "INSERT INTO study_sessions (user_id,plan_id,subject,duration,notes) VALUES (?,?,?,?,?)",
        (uid, data.get("plan_id"), subject, int(duration), data.get("notes",""))
    )
    return jsonify(db.fetchone("SELECT * FROM study_sessions WHERE id=?", (sid,))), 201


# ══════════════════════════════════════════════════════════════════════════════
#  DASHBOARD STATS
# ══════════════════════════════════════════════════════════════════════════════

@plans_bp.route("/stats", methods=["GET"])
@jwt_required()
def stats():
    uid = int(get_jwt_identity())

    total_plans  = db.fetchone("SELECT COUNT(*) n FROM study_plans WHERE user_id=?", (uid,))["n"]
    done_tasks   = db.fetchone("SELECT COUNT(*) n FROM tasks WHERE user_id=? AND status='done'", (uid,))["n"]
    pend_tasks   = db.fetchone("SELECT COUNT(*) n FROM tasks WHERE user_id=? AND status='pending'", (uid,))["n"]
    total_mins   = db.fetchone("SELECT COALESCE(SUM(duration),0) n FROM study_sessions WHERE user_id=?", (uid,))["n"]
    week_sess    = db.fetchone(
        "SELECT COUNT(*) n FROM study_sessions WHERE user_id=? AND date>=date('now','-7 days')", (uid,)
    )["n"]
    recent       = db.fetchall(
        "SELECT * FROM study_sessions WHERE user_id=? ORDER BY date DESC LIMIT 5", (uid,)
    )
    upcoming     = db.fetchall(
        "SELECT * FROM tasks WHERE user_id=? AND status='pending' AND due_date!='' ORDER BY due_date ASC LIMIT 5",
        (uid,)
    )

    return jsonify({
        "total_plans":       total_plans,
        "completed_tasks":   done_tasks,
        "pending_tasks":     pend_tasks,
        "total_study_hours": round(total_mins / 60, 1),
        "sessions_this_week": week_sess,
        "recent_sessions":   recent,
        "upcoming_tasks":    upcoming,
    }), 200
