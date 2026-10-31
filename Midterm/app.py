import os
import psycopg2
from psycopg2.extras import RealDictCursor #возвращает запись в виде словаря
from flask import Flask, jsonify, request

app = Flask(__name__)


# Подключение к PostgreSQL
def get_db_connection():
    connection = psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        database=os.getenv("DB_NAME", "astralite"),
        user=os.getenv("DB_USER", "astralite"),
        password=os.getenv("DB_PASSWORD"),
        port=os.getenv("DB_PORT", "5433")
    )

    return connection


# Главная страница
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "application": "AstraLite API",
        "status": "running"
    })


# Получение всех настроений из PostgreSQL
@app.route("/moods", methods=["GET"])
def get_moods():
    connection = get_db_connection()

    try:
        with connection.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                "SELECT id, mood, zodiac FROM moods ORDER BY id"
            )

            moods = cursor.fetchall()

        return jsonify(moods), 200

    finally:
        connection.close()

# Создание насторение
@app.route("/moods", methods=["POST"])
def create_mood():
    data = request.get_json(silent=True) #преобразует json в питон словарь

    if not isinstance(data, dict) or not data.get("mood") or not data.get("zodiac"):
        return jsonify({"error": "mood and zodiac are required"}), 400

    connection = get_db_connection()

    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                INSERT INTO moods (mood, zodiac)
                VALUES (%s, %s)
                RETURNING id, mood, zodiac
                """,
                (data["mood"], data["zodiac"])
            )

            new_mood = cursor.fetchone()

        connection.commit()

        return jsonify(new_mood), 201

    except Exception:
        connection.rollback() #отменяет изменения тек транзак
        raise #повторно выбрасывает искл

    finally:
        connection.close()


# Получение настроения по ID
@app.route("/moods/<int:mood_id>", methods=["GET"])
def get_mood(mood_id):
    connection = get_db_connection()

    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT id, mood, zodiac FROM moods WHERE id = %s",
                (mood_id,)
            )

            mood = cursor.fetchone()

        if mood is None:
            return jsonify({"error": "Mood not found"}), 404

        return jsonify(mood), 200

    finally:
        connection.close()


# Обновление настроения по ID
@app.route("/moods/<int:mood_id>", methods=["PUT"])
def update_mood(mood_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data.get("mood") or not data.get("zodiac"):
        return jsonify({"error": "mood and zodiac are required"}), 400

    connection = get_db_connection()

    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                UPDATE moods
                SET mood = %s, zodiac = %s
                WHERE id = %s
                RETURNING id, mood, zodiac
                """,
                (data["mood"], data["zodiac"], mood_id)
            )

            updated_mood = cursor.fetchone()

        if updated_mood is None:
            connection.rollback()
            return jsonify({"error": "Mood not found"}), 404

        connection.commit()

        return jsonify(updated_mood), 200

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

# Удаление настроения по ID
@app.route("/moods/<int:mood_id>", methods=["DELETE"])
def delete_mood(mood_id):
    connection = get_db_connection()

    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                DELETE FROM moods
                WHERE id = %s
                RETURNING id
                """,
                (mood_id,)
            )

            deleted_mood = cursor.fetchone()

        if deleted_mood is None:
            connection.rollback()
            return jsonify({"error": "Mood not found"}), 404

        connection.commit()

        return jsonify({"message": "Mood deleted successfully"}), 200

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    app.run(debug=True, port=5001)
