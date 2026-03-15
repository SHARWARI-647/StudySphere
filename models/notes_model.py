from typing import List, Tuple

from models.user_model import get_db_connection


def list_notes(subject: str | None = None, semester: str | None = None) -> List[dict]:
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    query = """
        SELECT n.*, u.name AS author_name, s.name AS subject_name
        FROM notes n
        JOIN users u ON n.user_id = u.id
        LEFT JOIN subjects s ON n.subject_id = s.id
        WHERE 1=1
    """
    params: list = []
    if subject:
        query += " AND s.name = %s"
        params.append(subject)
    if semester:
        query += " AND n.semester = %s"
        params.append(semester)

    query += " ORDER BY n.created_at DESC"

    cur.execute(query, tuple(params))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def _get_or_create_subject(cur, subject_name: str | None):
    if not subject_name:
        return None
    cur.execute("SELECT id FROM subjects WHERE name = %s", (subject_name,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute("INSERT INTO subjects (name) VALUES (%s)", (subject_name,))
    return cur.lastrowid


def save_note_metadata(
    user_id: int,
    title: str,
    subject_name: str | None,
    semester: str | None,
    filename: str,
):
    conn = get_db_connection()
    cur = conn.cursor()

    subject_id = _get_or_create_subject(cur, subject_name)

    cur.execute(
        """
        INSERT INTO notes (user_id, subject_id, title, semester, filename)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (user_id, subject_id, title, semester, filename),
    )
    conn.commit()
    cur.close()
    conn.close()


def get_note_by_id(note_id: int) -> dict | None:
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM notes WHERE id = %s", (note_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row


def get_note_summary(note_id: int) -> str | None:
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT summary FROM note_summaries WHERE note_id = %s", (note_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if row:
        return row[0]
    return None


def save_note_summary(note_id: int, summary: str) -> None:
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO note_summaries (note_id, summary)
        VALUES (%s, %s)
        ON DUPLICATE KEY UPDATE summary = VALUES(summary), generated_at = CURRENT_TIMESTAMP
        """,
        (note_id, summary),
    )
    conn.commit()
    cur.close()
    conn.close()


def get_note_quiz(note_id: int) -> list[dict]:
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT question, answer FROM note_quizzes WHERE note_id = %s ORDER BY id ASC",
        (note_id,),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def save_note_quiz(note_id: int, questions: list[dict]) -> None:
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM note_quizzes WHERE note_id = %s", (note_id,))
    for q in questions:
        cur.execute(
            "INSERT INTO note_quizzes (note_id, question, answer) VALUES (%s, %s, %s)",
            (note_id, q["question"], q["answer"]),
        )
    conn.commit()
    cur.close()
    conn.close()


def add_note_rating(note_id: int, user_id: int, rating: int):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO ratings (note_id, user_id, rating)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE rating = VALUES(rating)
        """,
        (note_id, user_id, rating),
    )
    conn.commit()
    cur.close()
    conn.close()


def add_note_comment(note_id: int, user_id: int, body: str):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO comments (note_id, user_id, body)
        VALUES (%s, %s, %s)
        """,
        (note_id, user_id, body),
    )
    conn.commit()
    cur.close()
    conn.close()


def delete_note(note_id: int, user_id: int) -> bool:
    """Delete a note if the user owns it. Returns True if deleted."""
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT id, user_id, filename FROM notes WHERE id = %s", (note_id,))
    row = cur.fetchone()
    if not row or row["user_id"] != user_id:
        cur.close()
        conn.close()
        return False
    # Delete related rows (ratings, comments, summaries, quizzes) then note
    cur.execute("DELETE FROM ratings WHERE note_id = %s", (note_id,))
    cur.execute("DELETE FROM comments WHERE note_id = %s", (note_id,))
    cur.execute("DELETE FROM note_summaries WHERE note_id = %s", (note_id,))
    cur.execute("DELETE FROM note_quizzes WHERE note_id = %s", (note_id,))
    cur.execute("DELETE FROM notes WHERE id = %s", (note_id,))
    conn.commit()
    cur.close()
    conn.close()
    return True


def get_note_with_feedback(note_id: int) -> Tuple[dict | None, list, list]:
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        """
        SELECT n.*, u.name AS author_name, s.name AS subject_name
        FROM notes n
        JOIN users u ON n.user_id = u.id
        LEFT JOIN subjects s ON n.subject_id = s.id
        WHERE n.id = %s
        """,
        (note_id,),
    )
    note = cur.fetchone()

    cur.execute(
        """
        SELECT r.*, u.name AS user_name
        FROM ratings r
        JOIN users u ON r.user_id = u.id
        WHERE r.note_id = %s
        """,
        (note_id,),
    )
    ratings = cur.fetchall()

    cur.execute(
        """
        SELECT c.*, u.name AS user_name
        FROM comments c
        JOIN users u ON c.user_id = u.id
        WHERE c.note_id = %s
        ORDER BY c.created_at ASC
        """,
        (note_id,),
    )
    comments = cur.fetchall()

    cur.close()
    conn.close()
    return note, ratings, comments

