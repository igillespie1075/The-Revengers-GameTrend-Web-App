"""Account storage using the application's MySQL connection."""

from __future__ import annotations

from typing import Any

import mysql.connector

from ProjectBe import get_db


def find_user_by_id(user_id: int):
    cursor = get_db().cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                id AS user_id,
                username,
                email,
                password_hash,
                created_at
            FROM users
            WHERE id = %s
            """,
            (user_id,),
        )

        return cursor.fetchone()

    finally:
        cursor.close()


def find_user_by_login(login: str):
    cursor = get_db().cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                id AS user_id,
                username,
                email,
                password_hash,
                created_at
            FROM users
            WHERE username = %s
               OR email = %s
            """,
            (login, login),
        )

        return cursor.fetchone()

    finally:
        cursor.close()


def create_user(
    username: str,
    email: str,
    password_hash: str,
) -> int:
    db = get_db()
    cursor = db.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO users (
                username,
                email,
                password_hash
            )
            VALUES (%s, %s, %s)
            """,
            (username, email, password_hash),
        )

        user_id = cursor.lastrowid
        db.commit()

        return user_id

    except mysql.connector.Error:
        db.rollback()
        raise

    finally:
        cursor.close()


def update_profile(
    user_id: int,
    username: str,
    email: str,
) -> None:
    db = get_db()
    cursor = db.cursor()

    try:
        cursor.execute(
            """
            UPDATE users
            SET username = %s,
                email = %s
            WHERE id = %s
            """,
            (username, email, user_id),
        )

        db.commit()

    except mysql.connector.Error:
        db.rollback()
        raise

    finally:
        cursor.close()


def change_password(
    user_id: int,
    password_hash: str,
) -> None:
    db = get_db()
    cursor = db.cursor()

    try:
        cursor.execute(
            """
            UPDATE users
            SET password_hash = %s
            WHERE id = %s
            """,
            (password_hash, user_id),
        )

        db.commit()

    except mysql.connector.Error:
        db.rollback()
        raise

    finally:
        cursor.close()


def delete_user(user_id: int) -> None:
    """Delete the account but preserve its anonymous votes."""

    db = get_db()
    cursor = db.cursor()

    try:
        # Remove account ownership while preserving submissions.
        cursor.execute(
            """
            UPDATE submissions
            SET user_id = NULL
            WHERE user_id = %s
            """,
            (user_id,),
        )

        cursor.execute(
            """
            DELETE FROM users
            WHERE id = %s
            """,
            (user_id,),
        )

        db.commit()

    except mysql.connector.Error:
        db.rollback()
        raise

    finally:
        cursor.close()


def link_submission(
    user_id: int,
    submission_id: int,
) -> None:
    """Associate a new submission with the signed-in user."""

    db = get_db()
    cursor = db.cursor()

    try:
        cursor.execute(
            """
            UPDATE submissions
            SET user_id = %s
            WHERE submission_id = %s
              AND user_id IS NULL
            """,
            (user_id, submission_id),
        )

        db.commit()

    except mysql.connector.Error:
        db.rollback()
        raise

    finally:
        cursor.close()


def submission_history(
    user_id: int,
) -> list[dict[str, Any]]:
    cursor = get_db().cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                s.submission_id,
                s.created_at,
                p.platform_name AS platform,

                MAX(
                    CASE
                        WHEN r.response_type = 'favorite'
                        THEN gm.game_name
                    END
                ) AS favorite,

                MAX(
                    CASE
                        WHEN r.response_type = 'most_played'
                        THEN gm.game_name
                    END
                ) AS most_played,

                MAX(
                    CASE
                        WHEN r.response_type = 'currently_playing'
                        THEN gm.game_name
                    END
                ) AS currently_playing

            FROM submissions AS s

            JOIN platforms AS p
                ON s.platform_id = p.platform_id

            LEFT JOIN responses AS r
                ON s.submission_id = r.submission_id

            LEFT JOIN games AS gm
                ON r.game_id = gm.game_id

            WHERE s.user_id = %s

            GROUP BY
                s.submission_id,
                s.created_at,
                p.platform_name

            ORDER BY
                s.created_at DESC,
                s.submission_id DESC

            LIMIT 100
            """,
            (user_id,),
        )

        return cursor.fetchall()

    finally:
        cursor.close()