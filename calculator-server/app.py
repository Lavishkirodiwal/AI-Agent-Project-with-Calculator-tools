from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime

app = Flask(__name__)
CORS(app)

# Temporary in-memory history
history = []


def calculate(operation, a, b):
    if operation == "sum":
        result = a + b

    elif operation == "minus":
        result = a - b

    elif operation == "multiply":
        result = a * b

    elif operation == "divide":
        if b == 0:
            raise ValueError("Cannot divide by zero")
        result = a / b

    else:
        raise ValueError("Invalid operation")

    # Save calculation in history
    record = {
        "operation": operation,
        "a": a,
        "b": b,
        "result": result,
        "timestamp": datetime.now().isoformat()
    }

    history.append(record)

    return record


# Addition API
@app.route("/sum", methods=["POST"])
def sum_api():
    data = request.get_json()
    try:
        return jsonify(calculate("sum", data["a"], data["b"]))
    except (ValueError, KeyError, TypeError) as e:
        return jsonify({"error": str(e)}), 400


# Subtraction API
@app.route("/minus", methods=["POST"])
def minus_api():
    data = request.get_json()
    try:
        return jsonify(calculate("minus", data["a"], data["b"]))
    except (ValueError, KeyError, TypeError) as e:
        return jsonify({"error": str(e)}), 400


# Multiplication API
@app.route("/multiply", methods=["POST"])
def multiply_api():
    data = request.get_json()
    try:
        return jsonify(calculate("multiply", data["a"], data["b"]))
    except (ValueError, KeyError, TypeError) as e:
        return jsonify({"error": str(e)}), 400


# Division API
@app.route("/divide", methods=["POST"])
def divide_api():
    data = request.get_json()
    try:
        return jsonify(calculate("divide", data["a"], data["b"]))
    except (ValueError, KeyError, TypeError) as e:
        return jsonify({"error": str(e)}), 400


# Server status API
@app.route("/status", methods=["GET"])
def status():
    return jsonify({
        "server": "Calculator Server",
        "status": "running",
        "history_count": len(history)
    })


# History API
@app.route("/history", methods=["GET"])
def get_history():
    return jsonify({
        "total": len(history),
        "history": history
    })


# Start server
if __name__ == "__main__":
    print("Calculator Server Starting...")
    app.run(host="127.0.0.1", port=5000, debug=True)
