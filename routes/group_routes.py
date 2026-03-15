import os
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_from_directory
from flask_login import login_required, current_user

from config import config
from models.user_model import get_db_connection


groups_bp = Blueprint("groups", __name__)


def _allowed_image(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in config.ALLOWED_IMAGE_EXTENSIONS


def _save_group_image(file):
    if not file or not file.filename:
        return None
    if not _allowed_image(file.filename):
        return None
    os.makedirs(config.GROUPS_UPLOAD_FOLDER, exist_ok=True)
    ext = file.filename.rsplit(".", 1)[1].lower()
    name = f"msg_{uuid.uuid4().hex[:12]}.{ext}"
    path = os.path.join(config.GROUPS_UPLOAD_FOLDER, name)
    file.save(path)
    return name


@groups_bp.route("/", methods=["GET", "POST"])
@login_required
def groups_home():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    if request.method == "POST":
        name = request.form.get("name")
        description = request.form.get("description")
        subject = request.form.get("subject")

        if not name:
            flash("Group name is required.", "danger")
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
                INSERT INTO study_groups (name, description, subject_id, owner_id)
                VALUES (%s, %s, %s, %s)
                """,
                (name, description, subject_id, current_user.id),
            )
            group_id = cur.lastrowid

            cur.execute(
                """
                INSERT INTO group_members (group_id, user_id, role)
                VALUES (%s, %s, %s)
                """,
                (group_id, current_user.id, "owner"),
            )

            conn.commit()
            flash("Study group created.", "success")

    cur.execute(
        """
        SELECT g.*, s.name AS subject_name
        FROM study_groups g
        LEFT JOIN subjects s ON g.subject_id = s.id
        ORDER BY g.created_at DESC
        """
    )
    groups = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("groups.html", groups=groups)


@groups_bp.route("/<int:group_id>", methods=["GET", "POST"])
@login_required
def group_detail(group_id: int):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    if request.method == "POST":
        body = request.form.get("body", "").strip()
        image_file = request.files.get("image")
        image_path = _save_group_image(image_file)
        if body or image_path:
            cur.execute(
                """
                INSERT INTO messages (group_id, user_id, body, image_path)
                VALUES (%s, %s, %s, %s)
                """,
                (group_id, current_user.id, body or "", image_path),
            )
            conn.commit()

    cur.execute(
        """
        SELECT g.*, s.name AS subject_name
        FROM study_groups g
        LEFT JOIN subjects s ON g.subject_id = s.id
        WHERE g.id = %s
        """,
        (group_id,),
    )
    group = cur.fetchone()

    cur.execute(
        """
        SELECT m.*, u.name AS author_name
        FROM messages m
        JOIN users u ON m.user_id = u.id
        WHERE m.group_id = %s
        ORDER BY m.created_at ASC
        """,
        (group_id,),
    )
    messages = cur.fetchall()

    cur.execute(
        """
        SELECT gm.*, u.name AS member_name
        FROM group_members gm
        JOIN users u ON gm.user_id = u.id
        WHERE gm.group_id = %s
        """,
        (group_id,),
    )
    members = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "group_detail.html",
        group=group,
        messages=messages,
        members=members,
    )


@groups_bp.route("/uploads/<path:filename>")
@login_required
def serve_image(filename):
    """Serve uploaded group message images."""
    return send_from_directory(config.GROUPS_UPLOAD_FOLDER, filename)

