from flask import Flask, jsonify, request
from datetime import datetime, timezone
import uuid

app = Flask(__name__)

# In-memory mock transaction store.
# Data resets whenever the application restarts.
transactions = []


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "application": "Enterprise DevOps Banking API",
        "status": "running"
    }), 200


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "UP",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200


@app.route("/transactions", methods=["GET"])
def get_transactions():
    return jsonify({
        "count": len(transactions),
        "transactions": transactions
    }), 200


@app.route("/transactions", methods=["POST"])
def create_transaction():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A JSON request body is required"}), 400

    amount = data.get("amount")
    transaction_type = data.get("type")

    if not isinstance(amount, (int, float)) or isinstance(amount, bool) or amount <= 0:
        return jsonify({"error": "Amount must be a positive number"}), 400

    if transaction_type not in ["credit", "debit"]:
        return jsonify({"error": "Type must be credit or debit"}), 400

    transaction = {
        "id": str(uuid.uuid4()),
        "amount": amount,
        "type": transaction_type,
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    transactions.append(transaction)

    return jsonify({
        "message": "Transaction created successfully",
        "transaction": transaction
    }), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
