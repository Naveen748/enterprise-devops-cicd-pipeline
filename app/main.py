import os
import sqlite3
import uuid

from datetime import datetime, timezone
from flask import Flask, jsonify, request

import psycopg
from psycopg.rows import dict_row


app = Flask(__name__)

app.config["DATABASE_PATH"] = os.getenv(
    "DATABASE_PATH", "/tmp/banking.db"
)

app.config["DATABASE_URL"] = os.getenv("DATABASE_URL")


def get_db():
    database_url = app.config.get("DATABASE_URL")

    if database_url:
        return psycopg.connect(
            database_url,
            row_factory=dict_row,
            connect_timeout=5
        )

    db_path = app.config["DATABASE_PATH"]
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    conn = sqlite3.connect(db_path, timeout=30)
    conn.row_factory = sqlite3.Row

    return conn


def init_db():
    conn = get_db()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id TEXT PRIMARY KEY,
                amount DOUBLE PRECISION NOT NULL,
                type TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()
    finally:
        conn.close()


def execute_query(conn, query, params=None):
    if app.config.get("DATABASE_URL"):
        query = query.replace("?", "%s")

    return conn.execute(query, params or ())


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "application": "Enterprise DevOps Banking API",
        "status": "running"
    }), 200


@app.route("/health", methods=["GET"])
def health():
    try:
        conn = get_db()
        conn.close()

        return jsonify({
            "status": "UP",
            "database": "connected",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }), 200

    except Exception:
        app.logger.exception("Database health check failed")

        return jsonify({
            "status": "DOWN",
            "database": "disconnected"
        }), 503


@app.route("/transactions", methods=["GET"])
def get_transactions():
    conn = get_db()

    try:
        rows = execute_query(
            conn,
            "SELECT * FROM transactions ORDER BY created_at"
        ).fetchall()

        transactions = [dict(row) for row in rows]

        return jsonify({
            "count": len(transactions),
            "transactions": transactions
        }), 200

    finally:
        conn.close()


@app.route("/transactions", methods=["POST"])
def create_transaction():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "A JSON request body is required"
        }), 400

    amount = data.get("amount")
    transaction_type = data.get("type")

    if (
        not isinstance(amount, (int, float))
        or isinstance(amount, bool)
        or amount <= 0
    ):
        return jsonify({
            "error": "Amount must be a positive number"
        }), 400

    if transaction_type not in ["credit", "debit"]:
        return jsonify({
            "error": "Type must be credit or debit"
        }), 400

    transaction = {
        "id": str(uuid.uuid4()),
        "amount": amount,
        "type": transaction_type,
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    conn = get_db()

    try:
        execute_query(
            conn,
            """
            INSERT INTO transactions (id, amount, type, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                transaction["id"],
                transaction["amount"],
                transaction["type"],
                transaction["created_at"]
            )
        )

        conn.commit()

    finally:
        conn.close()

    return jsonify({
        "message": "Transaction created successfully",
        "transaction": transaction
    }), 201


# Initialize the selected database when the application starts.
init_db()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
