from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models.user_model import get_db_connection

forum_bp = Blueprint("forum", __name__, url_prefix="/forum")

topics = [
    "Programming",
    "Data Structures",
    "Mathematics",
    "Electronics",
    "AI/ML",
    "Other"
]

@forum_bp.route("/ask", methods=["GET", "POST"])
@login_required
def ask_doubt():

    if request.method == "POST":

        title = request.form["title"]
        subject = request.form["subject"]
        subject_other = request.form.get("subject_other")
        body = request.form["body"]

        if subject == "Other" and subject_other:
            subject = subject_other

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
        INSERT INTO questions (user_id, title, subject, body)
        VALUES (%s,%s,%s,%s)
        """,(current_user.id,title,subject,body))

        conn.commit()
        cur.close()
        conn.close()

        flash("Doubt posted successfully!")

        return redirect(url_for("forum.forum_home"))

    return render_template("ask_doubt.html", topics=topics)


@forum_bp.route("/")
@login_required
def forum_home():

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT * FROM questions ORDER BY created_at DESC")
    questions = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("forum.html", questions=questions)