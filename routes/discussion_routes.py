from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from models.user_model import get_db_connection


discussion_bp = Blueprint("discussions", __name__)


@discussion_bp.route("/", methods=["GET", "POST"])
@login_required
def discussions_home():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    if request.method == "POST":
        title = request.form.get("title")
        subject = request.form.get("subject")
        body = request.form.get("body")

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
                INSERT INTO discussions (user_id, subject_id, title, body)
                VALUES (%s, %s, %s, %s)
                """,
                (current_user.id, subject_id, title, body),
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


@discussion_bp.route("/<int:discussion_id>", methods=["GET", "POST"])
@login_required
def discussion_detail(discussion_id: int):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    if request.method == "POST":
        body = request.form.get("body")
        if body:
            cur.execute(
                """
                INSERT INTO discussion_replies (discussion_id, user_id, body)
                VALUES (%s, %s, %s)
                """,
                (discussion_id, current_user.id, body),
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

