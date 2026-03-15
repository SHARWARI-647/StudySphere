from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user

from config import Config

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
from utils.ai_utils import get_ai_doubt_hint, get_ai_doubt_answer


doubts_bp = Blueprint("doubts", __name__)


# Smart Topic Categorization
DOUBT_TOPICS = [
    "Programming",
    "Data Structures",
    "Mathematics",
    "Electronics",
    "AI/ML",
    "Other"
]


# ================================
# LIST DOUBTS
# ================================
@doubts_bp.route("/", methods=["GET"])
@login_required
def list_doubts():

    subject = request.args.get("subject")

    doubts = get_all_doubts(subject_filter=subject)

    subjects_used = get_doubt_subjects()

    all_topics = list(
        dict.fromkeys(
            DOUBT_TOPICS + [s for s in subjects_used if s not in DOUBT_TOPICS]
        )
    )

    return render_template(
        "doubts.html",
        doubts=doubts,
        topics=all_topics,
        selected_topic=subject
    )


# ================================
# ASK DOUBT
# ================================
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

        adjust_user_points(
            current_user.id,
            points=2,
            doubts_asked=1
        )

        flash("Doubt posted successfully.", "success")

        return redirect(url_for("doubts.list_doubts"))

    return render_template("ask_doubt.html", topics=DOUBT_TOPICS)


# ================================
# DOUBT DETAIL + ANSWERS
# ================================
@doubts_bp.route("/<int:doubt_id>", methods=["GET", "POST"])
@login_required
def doubt_detail(doubt_id):

    if request.method == "POST":

        body = request.form.get("body")

        if not body:
            flash("Answer cannot be empty.", "danger")

        else:
            create_answer(current_user.id, doubt_id, body)

            adjust_user_points(
                current_user.id,
                points=5,
                answers_given=1
            )

            flash("Answer posted.", "success")

    doubt, answers = get_doubt_with_answers(doubt_id)

    return render_template(
        "doubt_detail.html",
        doubt=doubt,
        answers=answers
    )


# ================================
# UPVOTE ANSWER
# ================================
@doubts_bp.route("/answer/<int:answer_id>/upvote", methods=["POST"])
@login_required
def answer_upvote(answer_id):

    upvote_answer(answer_id, current_user.id)

    flash("Upvoted answer.", "success")

    return redirect(
        request.referrer or url_for("doubts.list_doubts")
    )


# ================================
# MARK BEST ANSWER
# ================================
@doubts_bp.route("/answer/<int:answer_id>/best", methods=["POST"])
@login_required
def answer_mark_best(answer_id):

    mark_best_answer(answer_id, current_user.id)

    flash("Marked as best answer.", "success")

    return redirect(
        request.referrer or url_for("doubts.list_doubts")
    )


# ================================
# AI DOUBT HINT (GEMINI)
# ================================
@doubts_bp.route("/<int:doubt_id>/ai-hint")
@login_required
def doubt_ai_hint(doubt_id):

    if not Config.GEMINI_API_KEY:
        return jsonify({"error": "Set GEMINI_API_KEY in .env file"}), 500

    doubt, _ = get_doubt_with_answers(doubt_id)

    if not doubt:
        return jsonify({"error": "Doubt not found"}), 404

    result = get_ai_doubt_hint(
        title=doubt.get("title", ""),
        body=doubt.get("body", ""),
        subject=doubt.get("subject_name"),
    )

    return jsonify(result)


# ================================
# AI FULL ANSWER
# ================================
@doubts_bp.route("/<int:doubt_id>/ai-answer")
@login_required
def doubt_ai_answer(doubt_id):

    doubt, _ = get_doubt_with_answers(doubt_id)

    if not doubt:
        return jsonify({"error": "Doubt not found"}), 404

    answer_text = get_ai_doubt_answer(
        title=doubt.get("title", ""),
        body=doubt.get("body", ""),
        subject=doubt.get("subject_name"),
    )

    return jsonify({"answer": answer_text})


# ================================
# POST AI ANSWER AS REPLY
# ================================
@doubts_bp.route("/<int:doubt_id>/answer-ai", methods=["POST"])
@login_required
def post_ai_answer(doubt_id):

    doubt, _ = get_doubt_with_answers(doubt_id)

    if not doubt:
        flash("Doubt not found.", "danger")
        return redirect(url_for("doubts.list_doubts"))

    answer_text = get_ai_doubt_answer(
        title=doubt.get("title", ""),
        body=doubt.get("body", ""),
        subject=doubt.get("subject_name"),
    )

    create_answer(current_user.id, doubt_id, answer_text)

    adjust_user_points(
        current_user.id,
        points=5,
        answers_given=1
    )

    flash("AI answer posted as reply.", "success")

    return redirect(
        url_for("doubts.doubt_detail", doubt_id=doubt_id)
    )