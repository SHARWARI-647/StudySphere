from flask import Blueprint, render_template
from flask_login import login_required

from models.user_model import get_db_connection


leaderboard_bp = Blueprint("leaderboard", __name__)


@leaderboard_bp.route("/")
@login_required
def show_leaderboard():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        """
        SELECT u.id, u.name,
               COALESCE(s.points, 0) AS coins,
               COALESCE(s.doubts_asked, 0) AS doubts_asked,
               COALESCE(s.answers_given, 0) AS answers_given,
               COALESCE(s.answers_accepted, 0) AS answers_accepted,
               COALESCE(s.notes_uploaded, 0) AS notes_uploaded
        FROM users u
        LEFT JOIN user_stats s ON s.user_id = u.id
        ORDER BY coins DESC
        LIMIT 50
        """
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("leaderboard.html", leaderboard=rows)

