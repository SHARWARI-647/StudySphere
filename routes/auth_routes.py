from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from models.user_model import User, get_db_connection


auth_bp = Blueprint("auth", __name__)
login_manager = LoginManager()
login_manager.login_view = "auth.login"


@login_manager.user_loader
def load_user(user_id):
    return User.get_by_id(user_id)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")
        branch = request.form.get("branch")
        semester = request.form.get("semester")

        if not all([name, email, password]):
            flash("Please fill in all required fields.", "danger")
            return redirect(url_for("auth.register"))

        hashed = generate_password_hash(password)

        conn = get_db_connection()
        cur = conn.cursor()

        # Check if email already exists
        cur.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cur.fetchone():
            flash("Email already registered. Please login.", "warning")
            cur.close()
            conn.close()
            return redirect(url_for("auth.login"))

        cur.execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (%s, %s, %s)
            """,
            (name, email, hashed),
        )
        user_id = cur.lastrowid

        cur.execute(
            """
            INSERT INTO profiles (user_id, branch, semester)
            VALUES (%s, %s, %s)
            """,
            (user_id, branch, semester),
        )

        conn.commit()
        cur.close()
        conn.close()

        flash("Registration successful. Please login.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = User.get_by_email(email)
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash("Logged in successfully.", "success")
            return redirect(url_for("auth.dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/dashboard")
@login_required
def dashboard():
    conn = get_db_connection()
    cur = conn.cursor()

    # Basic platform stats
    cur.execute("SELECT COUNT(*) FROM notes")
    total_notes = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM discussions")
    active_discussions = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM study_rooms")
    rooms = cur.fetchone()[0]

    cur.execute(
        "SELECT points FROM user_stats WHERE user_id = %s",
        (current_user.id,),
    )
    stats_row = cur.fetchone()
    reputation = stats_row[0] if stats_row else 0

    cur.close()
    conn.close()

    return render_template(
        "dashboard.html",
        user=current_user,
        total_notes=total_notes,
        active_discussions=active_discussions,
        upcoming_classes=rooms,
        reputation=reputation,
    )

