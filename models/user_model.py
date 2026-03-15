from dataclasses import dataclass

from flask_login import UserMixin
import mysql.connector

from config import config


def get_db_connection():
    return mysql.connector.connect(
        host=config.DB_HOST,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
    )


def ensure_user_stats(user_id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("INSERT IGNORE INTO user_stats (user_id) VALUES (%s)", (user_id,))
    conn.commit()
    cur.close()
    conn.close()


def adjust_user_points(
    user_id: int,
    points: int = 0,
    doubts_asked: int = 0,
    answers_given: int = 0,
    answers_accepted: int = 0,
    notes_uploaded: int = 0,
    ratings_received: int = 0,
):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("INSERT IGNORE INTO user_stats (user_id) VALUES (%s)", (user_id,))
    cur.execute(
        """
        UPDATE user_stats
        SET points = points + %s,
            doubts_asked = doubts_asked + %s,
            answers_given = answers_given + %s,
            answers_accepted = answers_accepted + %s,
            notes_uploaded = notes_uploaded + %s,
            ratings_received = ratings_received + %s
        WHERE user_id = %s
        """,
        (
            points,
            doubts_asked,
            answers_given,
            answers_accepted,
            notes_uploaded,
            ratings_received,
            user_id,
        ),
    )
    conn.commit()
    cur.close()
    conn.close()


@dataclass
class User(UserMixin):
    id: int
    name: str
    email: str
    password_hash: str

    @staticmethod
    def get_by_id(user_id):
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
        row = cur.fetchone()
        cur.close()
        conn.close()
        if row:
            ensure_user_stats(row["id"])
            return User(
                id=row["id"],
                name=row["name"],
                email=row["email"],
                password_hash=row["password_hash"],
            )
        return None

    @staticmethod
    def get_by_email(email):
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE email = %s", (email,))
        row = cur.fetchone()
        cur.close()
        conn.close()
        if row:
            ensure_user_stats(row["id"])
            return User(
                id=row["id"],
                name=row["name"],
                email=row["email"],
                password_hash=row["password_hash"],
            )
        return None

