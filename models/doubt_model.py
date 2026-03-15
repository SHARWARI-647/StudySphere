from typing import List, Tuple, Any

from models.user_model import get_db_connection


def get_all_doubts(subject_filter: str | None = None) -> List[dict]:
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    if subject_filter:
        cur.execute(
            """
            SELECT d.*, u.name AS author_name, s.name AS subject_name
            FROM doubts d
            JOIN users u ON d.user_id = u.id
            LEFT JOIN subjects s ON d.subject_id = s.id
            WHERE s.name = %s
            ORDER BY d.created_at DESC
            """,
            (subject_filter,),
        )
    else:
        cur.execute(
            """
            SELECT d.*, u.name AS author_name, s.name AS subject_name
            FROM doubts d
            JOIN users u ON d.user_id = u.id
            LEFT JOIN subjects s ON d.subject_id = s.id
            ORDER BY d.created_at DESC
            """
        )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def get_doubt_subjects() -> List[str]:
    """Distinct subject names used in doubts (for Smart Topic Categorization filter)."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT s.name FROM subjects s
        JOIN doubts d ON d.subject_id = s.id
        WHERE s.name IS NOT NULL AND s.name != ''
        ORDER BY s.name
        """
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [r[0] for r in rows]


def create_doubt(user_id: int, title: str, body: str, subject_name: str | None):
    conn = get_db_connection()
    cur = conn.cursor()

    subject_id = None
    if subject_name:
        cur.execute("SELECT id FROM subjects WHERE name = %s", (subject_name,))
        row = cur.fetchone()
        if row:
            subject_id = row[0]
        else:
            cur.execute(
                "INSERT INTO subjects (name) VALUES (%s)",
                (subject_name,),
            )
            subject_id = cur.lastrowid

    cur.execute(
        """
        INSERT INTO doubts (user_id, subject_id, title, body)
        VALUES (%s, %s, %s, %s)
        """,
        (user_id, subject_id, title, body),
    )
    conn.commit()
    cur.close()
    conn.close()


def get_doubt_with_answers(doubt_id: int) -> Tuple[dict | None, List[dict]]:
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        """
        SELECT d.*, u.name AS author_name, s.name AS subject_name
        FROM doubts d
        JOIN users u ON d.user_id = u.id
        LEFT JOIN subjects s ON d.subject_id = s.id
        WHERE d.id = %s
        """,
        (doubt_id,),
    )
    doubt = cur.fetchone()

    cur.execute(
        """
        SELECT a.*, u.name AS author_name
        FROM answers a
        JOIN users u ON a.user_id = u.id
        WHERE a.doubt_id = %s
        ORDER BY a.is_best DESC, a.upvotes DESC, a.created_at ASC
        """,
        (doubt_id,),
    )
    answers = cur.fetchall()

    cur.close()
    conn.close()
    return doubt, answers


def create_answer(user_id: int, doubt_id: int, body: str):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO answers (user_id, doubt_id, body)
        VALUES (%s, %s, %s)
        """,
        (user_id, doubt_id, body),
    )
    conn.commit()
    cur.close()
    conn.close()


def upvote_answer(answer_id: int, user_id: int):
    conn = get_db_connection()
    cur = conn.cursor()

    # Simple upvote counter; in a real app we'd prevent multiple votes
    cur.execute(
        "UPDATE answers SET upvotes = upvotes + 1 WHERE id = %s",
        (answer_id,),
    )

    conn.commit()
    cur.close()
    conn.close()


def mark_best_answer(answer_id: int, user_id: int):
    conn = get_db_connection()
    cur = conn.cursor()

    # Ensure the user owns the doubt
    cur.execute(
        """
        SELECT d.id
        FROM answers a
        JOIN doubts d ON a.doubt_id = d.id
        WHERE a.id = %s AND d.user_id = %s
        """,
        (answer_id, user_id),
    )
    row = cur.fetchone()
    if not row:
        cur.close()
        conn.close()
        return

    doubt_id = row[0]

    cur.execute(
        "UPDATE answers SET is_best = 0 WHERE doubt_id = %s",
        (doubt_id,),
    )
    cur.execute(
        "UPDATE answers SET is_best = 1 WHERE id = %s",
        (answer_id,),
    )

    conn.commit()
    cur.close()
    conn.close()

