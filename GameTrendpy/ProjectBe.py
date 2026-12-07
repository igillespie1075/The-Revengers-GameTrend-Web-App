import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import mysql.connector
from dotenv import load_dotenv
from flask import Flask, g, jsonify, render_template, request

load_dotenv()

app = Flask(__name__)

# Keys match the response_type ENUM in the responses table.
CATEGORIES = {
    "favorite": "Favorite Games",
    "most_played": "Most Played",
    "currently_playing": "Currently Playing",
}


# ---------- Database helpers ----------

def current_voting_week():
    """Return this week's Monday in Pacific time."""

    today = datetime.now(
        ZoneInfo("America/Los_Angeles")
    ).date()

    week_start = today - timedelta(
        days=today.weekday()
    )

    next_monday = week_start + timedelta(days=7)

    return week_start, next_monday




def get_db():
    """Open one MySQL connection per request and reuse it."""
    if "db" not in g:
        g.db = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "GamingTrends"),
        )

    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)

    if db is not None and db.is_connected():
        db.close()


def read_limit(default=3):
    """Read ?limit= from the URL; minimum 1, maximum 50."""
    try:
        limit = int(request.args.get("limit", default))
    except ValueError:
        limit = default

    return max(1, min(limit, 50))


def get_platform_names():
    """All platform names stored in the platforms table."""
    cursor = get_db().cursor()
    cursor.execute("SELECT platform_name FROM platforms ORDER BY platform_name")
    names = [row[0] for row in cursor.fetchall()]
    cursor.close()
    return names


def top_games(category, limit, platform=None):
    """Return the ranked games for one category (optionally for one platform).

    category=None counts all three categories together.
    """
    cursor = get_db().cursor(dictionary=True)

    sql = """
        SELECT g.game_name AS game, COUNT(*) AS votes
        FROM responses AS r
        JOIN games AS g
            ON r.game_id = g.game_id
        JOIN submissions AS s
            ON r.submission_id = s.submission_id
        JOIN platforms AS p
            ON s.platform_id = p.platform_id
        WHERE 1 = 1
    """

    parameters = []

    if category:
        sql += " AND r.response_type = %s"
        parameters.append(category)

    if platform:
        sql += " AND p.platform_name = %s"
        parameters.append(platform)

    sql += """
        GROUP BY g.game_id, g.game_name
        ORDER BY votes DESC, g.game_name ASC
        LIMIT %s
    """

    parameters.append(limit)

    cursor.execute(sql, tuple(parameters))
    rows = cursor.fetchall()
    cursor.close()

    return [
        {
            "rank": index + 1,
            "game": row["game"],
            "votes": row["votes"],
        }
        for index, row in enumerate(rows)
    ]


# ---------- Error handling ----------

@app.errorhandler(mysql.connector.Error)
def database_error(error):
    """Send a clear JSON message instead of a crash page when MySQL fails."""
    app.logger.error("Database error: %s",error)

    return jsonify({
        "error": (
            "Can't reach the database. Check that MySQL is running "
            "and that DB_NAME, DB_USER and DB_PASSWORD in .env are correct."
        )
    }), 503


# ---------- Page routes ----------

@app.get("/")
def home():
    return render_template("index.html")


@app.get("/results")
def results_page():
    return render_template("results.html")

@app.get("/submit")
def survey_page():
    return render_template("submit.html")


# ---------- API routes ----------

@app.get("/api/categories")
def list_categories():
    return jsonify([
        {"id": key, "title": title}
        for key, title in CATEGORIES.items()
    ])


@app.get("/api/platforms")
def list_platforms():
    return jsonify(get_platform_names())


@app.get("/api/games")
def list_games():
    """Games for the survey suggestions.

    ?platform=PlayStation only returns games available on that platform.
    With no platform, every game is returned.
    """
    platform = request.args.get("platform", "").strip() or None

    if platform and platform not in get_platform_names():
        return jsonify({"error": "Unknown platform"}), 400

    cursor = get_db().cursor()

    if platform:
        cursor.execute(
            """
            SELECT g.game_name
            FROM games AS g
            JOIN game_platforms AS gp
                ON gp.game_id = g.game_id
            JOIN platforms AS p
                ON p.platform_id = gp.platform_id
            WHERE p.platform_name = %s
            ORDER BY g.game_name
            """,
            (platform,),
        )
    else:
        cursor.execute("SELECT game_name FROM games ORDER BY game_name")

    names = [row[0] for row in cursor.fetchall()]
    cursor.close()
    return jsonify(names)


@app.get("/api/results")
def all_results():
    limit = read_limit()
    platform = request.args.get("platform", "").strip() or None

    if platform and platform not in get_platform_names():
        return jsonify({"error": "Unknown platform"}), 400

    results = [
        {
            "category": key,
            "title": title,
            "results": top_games(key, limit, platform),
        }
        for key, title in CATEGORIES.items()
    ]

    return jsonify({
        "platform": platform or "All platforms",
        "categories": results,
    })


@app.get("/api/results/<category>")
def one_result(category):
    if category not in CATEGORIES:
        return jsonify({
            "error": f"Unknown category '{category}'"
        }), 404

    platform = request.args.get("platform", "").strip() or None

    if platform and platform not in get_platform_names():
        return jsonify({"error": "Unknown platform"}), 400

    return jsonify({
        "category": category,
        "title": CATEGORIES[category],
        "platform": platform or "All platforms",
        "results": top_games(
            category,
            read_limit(),
            platform,
        ),
    })


@app.get("/api/summary")
def home_summary():
    """Everything the home page needs in one request: how many surveys have
    been submitted, plus each platform's top games.

    Optional query parameters:
      ?category=favorite | most_played | currently_playing | all  (default: favorite)
      ?limit=N  games per platform (default: 4)
    """
    category = request.args.get("category", "favorite")

    if category != "all" and category not in CATEGORIES:
        return jsonify({"error": f"Unknown category '{category}'"}), 400

    limit = read_limit(default=4)

    # Surveys submitted per platform. LEFT JOIN keeps platforms with 0 surveys.
    cursor = get_db().cursor(dictionary=True)
    cursor.execute(
        """
        SELECT p.platform_name AS platform, COUNT(s.submission_id) AS surveys
        FROM platforms AS p
        LEFT JOIN submissions AS s
            ON s.platform_id = p.platform_id
        GROUP BY p.platform_id, p.platform_name
        ORDER BY p.platform_name
        """
    )
    platform_rows = cursor.fetchall()
    cursor.close()

    platforms = [
        {
            "platform": row["platform"],
            "surveys": row["surveys"],
            "top_games": top_games(
                None if category == "all" else category,
                limit,
                row["platform"],
            ),
        }
        for row in platform_rows
    ]

    return jsonify({
        "category": category,
        "title": "All categories" if category == "all" else CATEGORIES[category],
        "total_surveys": sum(p["surveys"] for p in platforms),
        "platforms": platforms,
    })


@app.post("/api/responses")
def add_response():
    """Save one submission (platform) plus three responses (one per category).

    Every game must already exist in the games table, otherwise the
    submission is rejected with an error naming the offending field.
    """
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must contain JSON"
        }), 400

    user = getattr(g, "account_user", None)

    if user is None:
        return jsonify({
            "error": "You must be logged in to submit votes.",
            "login_url": "/account/login?next=/submit",
        }), 401

    platform = str(data.get("platform", "")).strip()

    choices = {
        "favorite": str(data.get("favorite", "")).strip(),
        "most_played": str(data.get("most_played", "")).strip(),
        "currently_playing": str(
            data.get("currently_playing", "")
        ).strip(),
    }

    labels = {
        "favorite": "Favorite game",
        "most_played": "Most-played game",
        "currently_playing": "Currently playing",
    }

    if not platform:
        return jsonify({
            "error": "Please select a platform",
            "field": "platform",
        }), 400

    for category, game in choices.items():
        if not game:
            return jsonify({
                "error": f"{labels[category]} is required",
                "field": category,
            }), 400

        if len(game) > 100:
            return jsonify({
                "error": f"{labels[category]} cannot exceed 100 characters",
                "field": category,
            }), 400

    db = get_db()
    cursor = db.cursor(dictionary=True)
    week_start, next_monday = current_voting_week()

    try:


        cursor.execute(
            """
            SELECT submission_id
            FROM submissions
            WHERE user_id = %s
            AND week_start = %s
            LIMIT 1
            """,
            (
                user["user_id"],
                week_start,
            ),
        )

        existing_vote = cursor.fetchone()

        if existing_vote is not None:
            return jsonify({
                "error": (
                    "You have already voted this week. "
                    f"You can vote again on "
                    f"{next_monday.strftime('%A, %B %d')}."
                ),
                "next_vote_date": next_monday.isoformat(),
            }), 409
        # 1. Platform must exist.
        cursor.execute(
            "SELECT platform_id FROM platforms WHERE platform_name = %s",
            (platform,),
        )
        platform_row = cursor.fetchone()

        if platform_row is None:
            return jsonify({
                "error": "Please select a valid platform",
                "field": "platform",
            }), 400

        # 2. Every game must exist AND be available on the chosen platform.
        game_ids = {}

        for category, game in choices.items():


            
            cursor.execute(
                
                """
                SELECT g.game_id
                FROM games AS g
                JOIN game_platforms AS gp
                    ON gp.game_id = g.game_id
                WHERE BINARY g.game_name = %s
                  AND gp.platform_id = %s
                """,
                (game, platform_row["platform_id"]),
            )
            game_row = cursor.fetchone()

            if game_row is None:
                return jsonify({
                    "error": (
                        f'"{game}" is not on our {platform} game list. '
                        "Please choose a game from the suggestions."
                    ),
                    "field": category,
                }), 400

            game_ids[category] = game_row["game_id"]

        # 3. Save the submission and its three responses together.
        cursor.execute(
            """
            INSERT INTO submissions (
            user_id,
            platform_id,
            week_start
        )
            VALUES (%s, %s, %s)
            """,
            (
                user["user_id"],
                platform_row["platform_id"],
                week_start,
            ),
        )
        submission_id = cursor.lastrowid

        cursor.executemany(
            """
            INSERT INTO responses (submission_id, game_id, response_type)
            VALUES (%s, %s, %s)
            """,
            [
                (submission_id, game_ids[category], category)
                for category in choices
            ],
        )

        db.commit()

    except mysql.connector.IntegrityError as error:
        db.rollback()

        if error.errno == 1062:
            return jsonify({
                "error": (
                    "You have already voted this week. "
                    f"You can vote again on "
                    f"{next_monday.strftime('%A, %B %d')}."
                ),
                "next_vote_date": next_monday.isoformat(),
            }), 409

        raise

    except mysql.connector.Error:
        db.rollback()

        return jsonify({
            "error": "The response could not be saved"
        }), 500        

    except mysql.connector.Error:
        db.rollback()

        return jsonify({
            "error": "The response could not be saved"
        }), 500

    finally:
        cursor.close()

    return jsonify({
        "message": "Response recorded",
        "submission_id": submission_id,
    }), 201


@app.get("/api/game-of-the-month")
def game_of_the_month():
    now = datetime.now(
        ZoneInfo("America/Los_Angeles")
    )

    month_start = now.date().replace(day=1)

    if month_start.month == 12:
        next_month = month_start.replace(
            year=month_start.year + 1,
            month=1,
        )
    else:
        next_month = month_start.replace(
            month=month_start.month + 1,
        )

    cursor = get_db().cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                g.game_name,
                COUNT(r.response_id) AS votes
            FROM responses AS r
            JOIN games AS g
                ON r.game_id = g.game_id
            JOIN submissions AS s
                ON r.submission_id = s.submission_id
            WHERE s.created_at >= %s
              AND s.created_at < %s
            GROUP BY
                g.game_id,
                g.game_name
            ORDER BY
                votes DESC,
                g.game_name ASC
            LIMIT 1
            """,
            (
                month_start,
                next_month,
            ),
        )

        top_game = cursor.fetchone()

    finally:
        cursor.close()

    return jsonify({
        "month": now.strftime("%B %Y"),
        "game": (
            top_game["game_name"]
            if top_game
            else None
        ),
        "votes": (
            top_game["votes"]
            if top_game
            else 0
        ),
    })

if __name__ == "__main__":
    # Debug mode shows a code-running error page, so it is off unless
    # FLASK_DEBUG=1 is set in your own .env file.
    debug_mode = os.getenv("FLASK_DEBUG") == "1"
    app.run(debug=debug_mode, port=5000)