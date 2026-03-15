from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required

from models.user_model import get_db_connection


whiteboard_bp = Blueprint("whiteboard", __name__)


@whiteboard_bp.route("/")
@login_required
def whiteboard_page():
    room_id = request.args.get("room", type=int, default=0)
    return render_template("whiteboard.html", room_id=room_id)


@whiteboard_bp.route("/state")
@login_required
def get_state():
    room_id = request.args.get("room", type=int, default=0)
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT data FROM whiteboard_data WHERE room_id = %s", (room_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if row and row[0]:
        import json
        try:
            return jsonify(json.loads(row[0]))
        except Exception:
            pass
    return jsonify({})


@whiteboard_bp.route("/state", methods=["POST"])
@login_required
def save_state():
    room_id = request.json.get("room_id", 0) if request.is_json else 0
    data = request.json.get("data", {}) if request.is_json else {}
    conn = get_db_connection()
    cur = conn.cursor()
    import json
    cur.execute(
        """
        INSERT INTO whiteboard_data (room_id, data)
        VALUES (%s, %s)
        ON DUPLICATE KEY UPDATE data = VALUES(data), updated_at = CURRENT_TIMESTAMP
        """,
        (room_id, json.dumps(data)),
    )
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"ok": True})
