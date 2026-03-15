from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user

from models.doubt_model import (
    get_all_doubts,
    get_doubt_subjects,
    create_doubt,
    get_doubt_with_answers,
    create_answer,
    upvote_answer,
    mark_best_answer,
)
from models.user_model import adjust_user_points
from utils.ai_utils import get_ai_doubt_hint


doubts_bp = Blueprint("doubts", __name__)


# Smart Topic Categorization: predefined categories
DOUBT_TOPICS = ["Programming", "Data Structures", "Mathematics", "Electronics", "AI/ML", "Other"]


@doubts_bp.route("/", methods=["GET"])
@login_required
def list_doubts():
    subject = request.args.get("subject")
    doubts = get_all_doubts(subject_filter=subject)
    subjects_used = get_doubt_subjects()
    # Merge predefined topics with ones already in DB for filter dropdown
    all_topics = list(dict.fromkeys(DOUBT_TOPICS + [s for s in subjects_used if s not in DOUBT_TOPICS]))
    return render_template("doubts.html", doubts=doubts, topics=all_topics, selected_topic=subject)


@doubts_bp.route("/ask", methods=["GET", "POST"])
@login_required
def ask_doubt():
    if request.method == "POST":
        title = request.form.get("title")
        body = request.form.get("body")
        subject = request.form.get("subject")
        if subject == "Other":
            subject = request.form.get("subject_other", "").strip() or None
        elif not subject:
            subject = None

        if not title or not body:
            flash("Title and description are required.", "danger")
            return redirect(url_for("doubts.ask_doubt"))

        create_doubt(current_user.id, title, body, subject)
        adjust_user_points(current_user.id, points=2, doubts_asked=1)
        flash("Doubt posted successfully.", "success")
        return redirect(url_for("doubts.list_doubts"))

    return render_template("ask_doubt.html", topics=DOUBT_TOPICS)


@doubts_bp.route("/<int:doubt_id>", methods=["GET", "POST"])
@login_required
def doubt_detail(doubt_id):
    if request.method == "POST":
        body = request.form.get("body")
        if not body:
            flash("Answer cannot be empty.", "danger")
        else:
            create_answer(current_user.id, doubt_id, body)
            adjust_user_points(current_user.id, points=5, answers_given=1)
            flash("Answer posted.", "success")

    doubt, answers = get_doubt_with_answers(doubt_id)
    return render_template("doubt_detail.html", doubt=doubt, answers=answers)


@doubts_bp.route("/answer/<int:answer_id>/upvote", methods=["POST"])
@login_required
def answer_upvote(answer_id):
    upvote_answer(answer_id, current_user.id)
    flash("Upvoted answer.", "success")
    return redirect(request.referrer or url_for("doubts.list_doubts"))


@doubts_bp.route("/answer/<int:answer_id>/best", methods=["POST"])
@login_required
def answer_mark_best(answer_id):
    mark_best_answer(answer_id, current_user.id)
    flash("Marked as best answer.", "success")
    return redirect(request.referrer or url_for("doubts.list_doubts"))


@doubts_bp.route("/<int:doubt_id>/ai-hint")
@login_required
def doubt_ai_hint(doubt_id):
    """AI Doubt Solver: instant hint and step-by-step explanation for this doubt."""
    doubt, _ = get_doubt_with_answers(doubt_id)
    if not doubt:
        return jsonify({"error": "Doubt not found"}), 404
    result = get_ai_doubt_hint(
        title=doubt.get("title", ""),
        body=doubt.get("body", ""),
        subject=doubt.get("subject_name"),
    )
    return jsonify(result)

