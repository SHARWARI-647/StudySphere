from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from models.user_model import get_db_connection
from utils.ai_utils import get_study_guidance, get_study_roadmap, get_suggested_videos


pomodoro_bp = Blueprint("pomodoro", __name__)


@pomodoro_bp.route("/", methods=["GET", "POST"])
@login_required
def rooms_home():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    if request.method == "POST":
        name = request.form.get("name")
        subject = request.form.get("subject")
        pomodoro = int(request.form.get("pomodoro") or 25)
        brk = int(request.form.get("break") or 5)

        if not name:
            flash("Room name is required.", "danger")
        else:
            cur.execute(
                """
                INSERT INTO study_rooms (name, subject, owner_id, pomodoro_minutes, break_minutes)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (name, subject, current_user.id, pomodoro, brk),
            )
            conn.commit()
            flash("Study room created.", "success")

    cur.execute(
        """
        SELECT r.*, u.name AS owner_name
        FROM study_rooms r
        JOIN users u ON r.owner_id = u.id
        ORDER BY r.created_at DESC
        """
    )
    rooms = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("pomodoro_rooms.html", rooms=rooms)


@pomodoro_bp.route("/<int:room_id>")
@login_required
def room_detail(room_id: int):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        """
        SELECT r.*, u.name AS owner_name
        FROM study_rooms r
        JOIN users u ON r.owner_id = u.id
        WHERE r.id = %s
        """,
        (room_id,),
    )
    room = cur.fetchone()
    cur.close()
    conn.close()
    if not room:
        flash("Room not found.", "danger")
        return redirect(url_for("pomodoro.rooms_home"))

    subject = room.get("subject") or ""
    # AI-powered guidance, roadmap, and study materials for virtual study
    focus_guidance = get_study_guidance(subject, "focus")
    break_guidance = get_study_guidance(subject, "break")
    roadmap = get_study_roadmap(subject)
    suggested_videos = get_suggested_videos(subject, limit=5)

    return render_template(
        "pomodoro_room_detail.html",
        room=room,
        focus_guidance=focus_guidance,
        break_guidance=break_guidance,
        roadmap=roadmap,
        suggested_videos=suggested_videos,
    )

