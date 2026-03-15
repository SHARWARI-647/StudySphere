from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from models.user_model import get_db_connection


groups_bp = Blueprint("groups", __name__)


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
        body = request.form.get("body")
        if body:
            cur.execute(
                """
                INSERT INTO messages (group_id, user_id, body)
                VALUES (%s, %s, %s)
                """,
                (group_id, current_user.id, body),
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

