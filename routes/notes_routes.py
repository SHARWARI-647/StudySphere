import os

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    send_from_directory,
    jsonify,
)
from flask_login import login_required, current_user

from config import config
from models.notes_model import (
    list_notes,
    save_note_metadata,
    get_note_by_id,
    add_note_rating,
    add_note_comment,
    get_note_with_feedback,
    get_note_summary,
    save_note_summary,
    get_note_quiz,
    save_note_quiz,
    delete_note as delete_note_model,
)
from models.user_model import adjust_user_points
from utils.ai_utils import (
    extract_text_from_file,
    summarize_text_with_ai,
    generate_quiz_with_ai,
    suggest_answer_for_quiz,
)


notes_bp = Blueprint("notes", __name__)


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in config.ALLOWED_NOTE_EXTENSIONS


@notes_bp.route("/", methods=["GET"])
@login_required
def notes_library():
    subject = request.args.get("subject")
    semester = request.args.get("semester")
    notes = list_notes(subject=subject, semester=semester)
    return render_template("notes.html", notes=notes)


@notes_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload_note():
    if request.method == "POST":
        title = request.form.get("title")
        subject = request.form.get("subject")
        semester = request.form.get("semester")
        file = request.files.get("file")

        if not title or not file:
            flash("Title and file are required.", "danger")
            return redirect(url_for("notes.upload_note"))

        if not allowed_file(file.filename):
            flash("Invalid file type.", "danger")
            return redirect(url_for("notes.upload_note"))

        os.makedirs(config.NOTES_UPLOAD_FOLDER, exist_ok=True)
        filename = file.filename
        save_path = os.path.join(config.NOTES_UPLOAD_FOLDER, filename)
        file.save(save_path)

        save_note_metadata(
            user_id=current_user.id,
            title=title,
            subject_name=subject,
            semester=semester,
            filename=filename,
        )

        adjust_user_points(current_user.id, points=3, notes_uploaded=1)

        flash("Note uploaded successfully.", "success")
        return redirect(url_for("notes.notes_library"))

    return render_template("upload_note.html")


@notes_bp.route("/delete/<int:note_id>", methods=["POST"])
@login_required
def delete_note(note_id: int):
    note = get_note_by_id(note_id)
    if not note:
        flash("Note not found.", "danger")
        return redirect(url_for("notes.notes_library"))
    if note["user_id"] != current_user.id:
        flash("You can only delete your own notes.", "danger")
        return redirect(url_for("notes.notes_library"))
    if not delete_note_model(note_id, current_user.id):
        flash("Could not delete note.", "danger")
        return redirect(url_for("notes.notes_library"))
    # Optionally remove file from disk (same filename might be used by another note in old design)
    file_path = os.path.join(config.NOTES_UPLOAD_FOLDER, note["filename"])
    try:
        if os.path.isfile(file_path):
            os.remove(file_path)
    except OSError:
        pass
    flash("Note deleted.", "success")
    return redirect(url_for("notes.notes_library"))


@notes_bp.route("/download/<int:note_id>")
@login_required
def download_note(note_id: int):
    note = get_note_by_id(note_id)
    if not note:
        flash("Note not found.", "danger")
        return redirect(url_for("notes.notes_library"))

    return send_from_directory(
        config.NOTES_UPLOAD_FOLDER,
        note["filename"],
        as_attachment=True,
    )


@notes_bp.route("/view/<int:note_id>", methods=["GET", "POST"])
@login_required
def view_note(note_id: int):
    action = request.form.get("action") if request.method == "POST" else None

    if request.method == "POST" and action == "feedback":
        rating = request.form.get("rating")
        comment = request.form.get("comment")

        if rating:
            add_note_rating(note_id, current_user.id, int(rating))
        if comment:
            add_note_comment(note_id, current_user.id, comment)

        flash("Feedback submitted.", "success")

    if request.method == "POST" and action in {"summarize", "quiz"}:
        note = get_note_by_id(note_id)
        if note:
            file_path = os.path.join(config.NOTES_UPLOAD_FOLDER, note["filename"])
            try:
                text = extract_text_from_file(file_path)
            except Exception:
                text = ""
            if not (text and text.strip()):
                is_zip = note.get("filename", "").lower().endswith(".zip")
                if is_zip:
                    flash("Invalid or empty ZIP, or no supported files (PDF, DOC, DOCX, PPT, PPTX, TXT) inside. Use a valid ZIP of notes.", "warning")
                else:
                    flash("Could not read note content for AI features.", "warning")
            else:
                if action == "summarize":
                    summary = summarize_text_with_ai(text)
                    save_note_summary(note_id, summary)
                    flash("Notes summary generated.", "success")
                elif action == "quiz":
                    questions = generate_quiz_with_ai(text)
                    if questions:
                        save_note_quiz(note_id, questions)
                        flash("Quiz generated from notes.", "success")
                    else:
                        flash("Not enough content to generate quiz.", "warning")

    note, ratings, comments = get_note_with_feedback(note_id)
    summary = get_note_summary(note_id)
    quiz = get_note_quiz(note_id)

    return render_template(
        "note_detail.html",
        note=note,
        ratings=ratings,
        comments=comments,
        summary=summary,
        quiz=quiz,
    )


@notes_bp.route("/quiz/suggest", methods=["POST"])
@login_required
def quiz_suggest_answer():
    """AI suggests/feedback on the student's quiz answer. Expects JSON: question, user_answer, correct_answer, note_id (optional for context)."""
    data = request.get_json() or {}
    question = data.get("question", "").strip()
    user_answer = (data.get("user_answer") or "").strip()
    correct_answer = (data.get("correct_answer") or "").strip()
    note_id = data.get("note_id")

    note_context = None
    if note_id:
        note = get_note_by_id(int(note_id))
        if note:
            file_path = os.path.join(config.NOTES_UPLOAD_FOLDER, note["filename"])
            note_context = extract_text_from_file(file_path)

    result = suggest_answer_for_quiz(question, user_answer, correct_answer, note_context)
    return jsonify(result)

