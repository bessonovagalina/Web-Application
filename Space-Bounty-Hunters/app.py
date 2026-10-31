import os
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, jsonify, request

app = Flask(__name__)


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        database=os.getenv("DB_NAME", "bounty_hunters"),
        user=os.getenv("DB_USER", "astralite"),
        password=os.getenv("DB_PASSWORD"),
        port=os.getenv("DB_PORT", "5433"),
    )


def error(message, status=400):
    return jsonify({"error": message}), status


def positive_int(value, field):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{field} must be a positive integer")
    return value


def parse_bool(value, field):
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.lower() in ("true", "false"):
        return value.lower() == "true"
    raise ValueError(f"{field} must be true or false")


def query_nonnegative_number(field):
    raw = request.args.get(field)
    if raw is None:
        return None
    try:
        number = float(raw)
        if not (0 <= number < float("inf")):
            raise ValueError()
        return number
    except ValueError:
        raise ValueError(f"{field} must be a non-negative number")


def query_id(field):
    raw = request.args.get(field)
    if raw is None:
        return None
    try:
        return positive_int(int(raw), field)
    except (ValueError, TypeError):
        raise ValueError(f"{field} must be a positive integer")


@app.route("/", methods=["GET"])
def home():
    return jsonify({"application": "Space Bounty Hunters API", "status": "running"})


# Wanted criminals: list with combinable filters and safe sort options.
@app.route("/api/criminals/", methods=["GET"])
def get_criminals():
    try:
        minimum = query_nonnegative_number("min_reward")
        maximum = query_nonnegative_number("max_reward")
        if minimum is not None and maximum is not None and minimum > maximum:
            return error("min_reward cannot exceed max_reward")
        conditions = []
        params = []
        if minimum is not None:
            conditions.append("reward >= %s")
            params.append(minimum)
        if maximum is not None:
            conditions.append("reward <= %s")
            params.append(maximum)
        for field in ("armed", "has_crew", "escape_master"):
            raw = request.args.get(field)
            if raw is not None:
                conditions.append(f"{field} = %s")  # hardcoded whitelist only
                params.append(parse_bool(raw, field))
        sort = request.args.get("sort", "reward")
        if sort not in ("reward", "-reward"):
            return error("sort must be reward or -reward")
    except ValueError as exc:
        return error(str(exc))

    sql = "SELECT * FROM wanted_criminals"
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY reward " + ("DESC" if sort == "-reward" else "ASC") + ", id ASC"
    connection = get_db_connection()
    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(sql, params)
            criminals = cursor.fetchall()
        return jsonify(criminals), 200
    finally:
        connection.close()


@app.route("/api/criminals/<int:criminal_id>/", methods=["GET"])
def get_criminal(criminal_id):
    connection = get_db_connection()
    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("SELECT * FROM wanted_criminals WHERE id = %s", (criminal_id,))
            criminal = cursor.fetchone()
        if criminal is None:
            return error("Criminal not found", 404)
        return jsonify(criminal), 200
    finally:
        connection.close()


@app.route("/api/hunts/", methods=["GET"])
def get_hunts():
    try:
        criminal_id = query_id("criminal_id")
    except ValueError as exc:
        return error(str(exc))
    connection = get_db_connection()
    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            if criminal_id is None:
                cursor.execute("SELECT * FROM hunt_logs ORDER BY id")
            else:
                cursor.execute("SELECT * FROM hunt_logs WHERE criminal_id = %s ORDER BY id", (criminal_id,))
            hunts = cursor.fetchall()
        return jsonify(hunts), 200
    finally:
        connection.close()


@app.route("/api/hunts/<int:hunt_id>/", methods=["GET"])
def get_hunt(hunt_id):
    connection = get_db_connection()
    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("SELECT * FROM hunt_logs WHERE id = %s", (hunt_id,))
            hunt = cursor.fetchone()
        if hunt is None:
            return error("Hunt log not found", 404)
        return jsonify(hunt), 200
    finally:
        connection.close()


@app.route("/api/hunts/", methods=["POST"])
def create_hunt():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("A JSON object is required")
    try:
        criminal_id = positive_int(data.get("criminal_id"), "criminal_id")
        success = parse_bool(data.get("success"), "success")
        notes = data.get("notes")
        if not isinstance(notes, str):
            raise ValueError("notes must be a string")
        if "created_at" in data or "id" in data:
            raise ValueError("id and created_at are generated by the server")
    except ValueError as exc:
        return error(str(exc))

    connection = get_db_connection()
    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("SELECT id FROM wanted_criminals WHERE id = %s", (criminal_id,))
            if cursor.fetchone() is None:
                return error("Criminal not found", 404)
            cursor.execute(
                """INSERT INTO hunt_logs (criminal_id, success, notes)
                   VALUES (%s, %s, %s)
                   RETURNING id, criminal_id, success, notes, created_at""",
                (criminal_id, success, notes),
            )
            hunt = cursor.fetchone()
        connection.commit()
        return jsonify(hunt), 201
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


@app.route("/api/hunts/<int:hunt_id>/", methods=["PATCH"])
def update_hunt(hunt_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return error("A non-empty JSON object is required")
    if set(data) - {"success", "notes"}:
        return error("Only success and notes can be updated")
    updates = []
    params = []
    try:
        if "success" in data:
            updates.append("success = %s")
            params.append(parse_bool(data["success"], "success"))
        if "notes" in data:
            if not isinstance(data["notes"], str):
                raise ValueError("notes must be a string")
            updates.append("notes = %s")
            params.append(data["notes"])
    except ValueError as exc:
        return error(str(exc))
    params.append(hunt_id)
    connection = get_db_connection()
    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "UPDATE hunt_logs SET " + ", ".join(updates) +
                " WHERE id = %s RETURNING id, criminal_id, success, notes, created_at",
                params,
            )
            hunt = cursor.fetchone()
        if hunt is None:
            connection.rollback()
            return error("Hunt log not found", 404)
        connection.commit()
        return jsonify(hunt), 200
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


@app.route("/api/hunts/<int:hunt_id>/", methods=["DELETE"])
def delete_hunt(hunt_id):
    connection = get_db_connection()
    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("DELETE FROM hunt_logs WHERE id = %s RETURNING id", (hunt_id,))
            deleted = cursor.fetchone()
        if deleted is None:
            connection.rollback()
            return error("Hunt log not found", 404)
        connection.commit()
        return jsonify({"message": "Hunt log deleted successfully"}), 200
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=False, port=5001)
