from flask import Blueprint, render_template, request
from flask_login import login_required, current_user

from models.user_model import get_db_connection
from routes.doubt_routes import DOUBT_TOPICS


matching_bp = Blueprint("matching", __name__)


def _skill_tier(points: int) -> str:
    """Same skill level buckets for peer matching."""
    p = points or 0
    if p < 15:
        return "beginner"
    if p < 50:
        return "intermediate"
    return "advanced"


@matching_bp.route("/")
@login_required
def smart_matching():
    subject = request.args.get("subject")

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    # Current user's profile and points (for same subject, same skill level)
    cur.execute(
        """
        SELECT p.branch, p.semester, COALESCE(st.points, 0) AS points
        FROM users u
        LEFT JOIN profiles p ON p.user_id = u.id
        LEFT JOIN user_stats st ON st.user_id = u.id
        WHERE u.id = %s
        """,
        (current_user.id,),
    )
    me = cur.fetchone()
    profile = {"branch": me["branch"], "semester": me["semester"]} if me else None
    my_points = (me["points"] or 0) if me else 0
    my_tier = _skill_tier(my_points)

    params = [current_user.id]
    where_clauses = ["u.id <> %s"]

    # Same branch
    if profile and profile.get("branch"):
        where_clauses.append("(p.branch = %s OR p.branch IS NULL)")
        params.append(profile["branch"])
    # Same semester
    if profile and profile.get("semester"):
        where_clauses.append("(p.semester = %s OR p.semester IS NULL)")
        params.append(profile["semester"])

    # Same subject / doubt topic: match users who have notes OR doubts in this subject
    subject_join = ""
    if subject:
        subject_join = """
            INNER JOIN (
                SELECT user_id FROM notes n JOIN subjects s ON n.subject_id = s.id WHERE s.name = %s
                UNION
                SELECT user_id FROM doubts d JOIN subjects s ON d.subject_id = s.id WHERE s.name = %s
            ) sub ON sub.user_id = u.id
        """
        params.append(subject)
        params.append(subject)

    where_sql = " AND ".join(where_clauses)

    query = f"""
        SELECT DISTINCT u.id, u.name, p.branch, p.semester, COALESCE(st.points, 0) AS points
        FROM users u
        LEFT JOIN profiles p ON p.user_id = u.id
        LEFT JOIN user_stats st ON st.user_id = u.id
        {subject_join}
        WHERE {where_sql}
        ORDER BY COALESCE(st.points, 0) DESC
        LIMIT 30
    """

    cur.execute(query, tuple(params))
    rows = cur.fetchall()

    # Build match reasons: same subject, same branch, same semester, same skill level
    matches = []
    for r in rows:
        reasons = []
        if subject:
            reasons.append("Same subject/topic")
        if profile and profile.get("branch") and r.get("branch") == profile["branch"]:
            reasons.append("Same branch")
        if profile and profile.get("semester") and r.get("semester") == profile["semester"]:
            reasons.append("Same semester")
        tier = _skill_tier(r.get("points") or 0)
        if tier == my_tier:
            reasons.append("Similar skill level")
        matches.append({
            "id": r["id"],
            "name": r["name"],
            "branch": r.get("branch"),
            "semester": r.get("semester"),
            "points": r.get("points"),
            "reasons": reasons,
        })

    # Build full subject list for search: predefined + any in DB
    cur.execute(
        "SELECT DISTINCT name FROM subjects WHERE name IS NOT NULL AND name != '' ORDER BY name"
    )
    db_subjects = [row["name"] for row in cur.fetchall() if row["name"]]
    all_subjects = list(dict.fromkeys(DOUBT_TOPICS + [s for s in db_subjects if s not in DOUBT_TOPICS]))

    cur.close()
    conn.close()

    return render_template(
        "matching.html",
        matches=matches,
        profile=profile,
        selected_subject=subject,
        subjects=all_subjects,
    )

