from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required
from models.user_model import get_db_connection
import json

whiteboard_bp = Blueprint("whiteboard", __name__, url_prefix="/whiteboard")


@whiteboard_bp.route("/")
@login_required
def whiteboard_page():
    room_id = request.args.get("room", type=int, default=1)
    return render_template("whiteboard.html", room_id=room_id)


@whiteboard_bp.route("/state")
@login_required
def get_state():
    room_id = request.args.get("room", type=int, default=1)

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT data FROM whiteboard_data WHERE room_id=%s", (room_id,))
    row = cur.fetchone()

    cur.close()
    conn.close()

    if row and row[0]:
        return jsonify(json.loads(row[0]))

    return jsonify({})


@whiteboard_bp.route("/state", methods=["POST"])
@login_required
def save_state():
    data = request.json
    room_id = data.get("room_id", 1)
    canvas_data = data.get("data", {})

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO whiteboard_data (room_id, data)
        VALUES (%s,%s)
        ON DUPLICATE KEY UPDATE data=%s
        """,
        (room_id, json.dumps(canvas_data), json.dumps(canvas_data))
    )

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({"status": "saved"})