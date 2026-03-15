import os
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from config import config
from models.user_model import get_db_connection


discussion_bp = Blueprint("discussions", __name__)


def _allowed_image(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in config.ALLOWED_IMAGE_EXTENSIONS


def _save_discussion_image(file, prefix="post"):
    if not file or not file.filename:
        return None
    if not _allowed_image(file.filename):
        return None
    os.makedirs(config.DISCUSSIONS_UPLOAD_FOLDER, exist_ok=True)
    ext = file.filename.rsplit(".", 1)[1].lower()
    name = f"{prefix}_{uuid.uuid4().hex[:12]}.{ext}"
    path = os.path.join(config.DISCUSSIONS_UPLOAD_FOLDER, name)
    file.save(path)
    return name


@discussion_bp.route("/", methods=["GET", "POST"])
@login_required
def discussions_home():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    if request.method == "POST":
        title = request.form.get("title")
        subject = request.form.get("subject")
        body = request.form.get("body", "").strip()
        image_file = request.files.get("image")
        image_path = _save_discussion_image(image_file, "post")

        if not title or not body:
            flash("Title and message are required.", "danger")
        else:
            subject_id = None
            if subject:
                cur.execute("SELECT id FROM subjects WHERE name = %s", (subject,))
                row = cur.fetchone()
                if row:
                    subject_id = row[0]
                else:
                    cur.execute(
                        "INSERT INTO subjects (name) VALUES (%s)",
                        (subject,),
                    )
                    subject_id = cur.lastrowid

            cur.execute(
                """
                INSERT INTO discussions (user_id, subject_id, title, body, image_path)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (current_user.id, subject_id, title, body, image_path),
            )
            conn.commit()
            flash("Discussion created.", "success")

    search = request.args.get("q")
    if search:
        cur.execute(
            """
            SELECT d.*, u.name AS author_name, s.name AS subject_name
            FROM discussions d
            JOIN users u ON d.user_id = u.id
            LEFT JOIN subjects s ON d.subject_id = s.id
            WHERE d.title LIKE %s OR d.body LIKE %s
            ORDER BY d.created_at DESC
            """,
            (f"%{search}%", f"%{search}%"),
        )
    else:
        cur.execute(
            """
            SELECT d.*, u.name AS author_name, s.name AS subject_name
            FROM discussions d
            JOIN users u ON d.user_id = u.id
            LEFT JOIN subjects s ON d.subject_id = s.id
            ORDER BY d.created_at DESC
            """
        )

    discussions = cur.fetchall()
    cur.close()
    conn.close()

    return render_template("discussion.html", discussions=discussions)


@discussion_bp.route("/uploads/<path:filename>")
@login_required
def serve_image(filename):
    """Serve uploaded discussion/reply images."""
    from flask import send_from_directory
    return send_from_directory(config.DISCUSSIONS_UPLOAD_FOLDER, filename)


@discussion_bp.route("/<int:discussion_id>", methods=["GET", "POST"])
@login_required
def discussion_detail(discussion_id: int):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    if request.method == "POST":
        body = request.form.get("body", "").strip()
        image_file = request.files.get("image")
        image_path = _save_discussion_image(image_file, "reply")
        if body or image_path:
            cur.execute(
                """
                INSERT INTO discussion_replies (discussion_id, user_id, body, image_path)
                VALUES (%s, %s, %s, %s)
                """,
                (discussion_id, current_user.id, body or "", image_path),
            )
            conn.commit()
            flash("Reply added.", "success")

    cur.execute(
        """
        SELECT d.*, u.name AS author_name, s.name AS subject_name
        FROM discussions d
        JOIN users u ON d.user_id = u.id
        LEFT JOIN subjects s ON d.subject_id = s.id
        WHERE d.id = %s
        """,
        (discussion_id,),
    )
    discussion = cur.fetchone()

    cur.execute(
        """
        SELECT r.*, u.name AS author_name
        FROM discussion_replies r
        JOIN users u ON r.user_id = u.id
        WHERE r.discussion_id = %s
        ORDER BY r.created_at ASC
        """,
        (discussion_id,),
    )
    replies = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("discussion_detail.html", discussion=discussion, replies=replies)

