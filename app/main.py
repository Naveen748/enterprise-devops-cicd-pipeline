import os
import sqlite3
import time
import uuid

from datetime import datetime, timezone
from flask import Flask, jsonify, request, g, Response

import psycopg
from psycopg.rows import dict_row

from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    CollectorRegistry,
    CONTENT_TYPE_LATEST,
    generate_latest,
)
from prometheus_client.multiprocess import MultiProcessCollector


app = Flask(__name__)

app.config["DATABASE_PATH"] = os.getenv(
    "DATABASE_PATH", "/tmp/banking.db"
)

app.config["DATABASE_URL"] = os.getenv("DATABASE_URL")


# Prometheus application metrics.
HTTP_REQUESTS = Counter(
    "banking_api_http_requests_total",
    "Total HTTP requests received by the Banking API",
    ["method", "endpoint", "status"]
)

HTTP_REQUEST_DURATION = Histogram(
    "banking_api_http_request_duration_seconds",
    "HTTP request processing duration in seconds",
    ["method", "endpoint"]
)

HTTP_REQUESTS_IN_PROGRESS = Gauge(
    "banking_api_http_requests_in_progress",
    "Number of HTTP requests currently being processed",
    ["method", "endpoint"],
    multiprocess_mode="livesum"
)


@app.before_request
def start_request_metrics():
    if request.endpoint == "metrics":
        return

    g.prometheus_start_time = time.perf_counter()

    HTTP_REQUESTS_IN_PROGRESS.labels(
        method=request.method,
        endpoint=request.endpoint or "unmatched"
    ).inc()


@app.after_request
def record_request_metrics(response):
    if request.endpoint == "metrics":
        return response

    start_time = getattr(g, "prometheus_start_time", None)

    if start_time is not None:
        endpoint = request.endpoint or "unmatched"
        method = request.method

        HTTP_REQUESTS.labels(
            method=method,
            endpoint=endpoint,
            status=str(response.status_code)
        ).inc()

        HTTP_REQUEST_DURATION.labels(
            method=method,
            endpoint=endpoint
        ).observe(time.perf_counter() - start_time)

        HTTP_REQUESTS_IN_PROGRESS.labels(
            method=method,
            endpoint=endpoint
        ).dec()

    return response


@app.route("/metrics", methods=["GET"])
def metrics():
    multiprocess_dir = os.getenv("PROMETHEUS_MULTIPROC_DIR")

    if multiprocess_dir:
        registry = CollectorRegistry()
        MultiProcessCollector(registry)

        output = generate_latest(registry)
    else:
        output = generate_latest()

    return Response(
        output,
        content_type=CONTENT_TYPE_LATEST
    )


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
