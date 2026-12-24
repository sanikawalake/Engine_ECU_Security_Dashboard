from flask import Flask, render_template, jsonify, request
from database import init_db, get_connection, log_event
from security import sign_message, verify_message
from datetime import datetime, timezone
import json

app = Flask(__name__)
init_db()

DEMO_ECU_ID = "ENGINE_ECU_001"

def current_time():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def process_message(message):
    """Verify a simulated Engine ECU message and record an OEM security event."""
    ecu_id = message.get("ecu_id", "")
    try:
        sequence = int(message.get("sequence_number"))
    except (TypeError, ValueError):
        sequence = -1

    conn = get_connection()
    row = conn.execute(
        "SELECT secret_key, active, last_sequence FROM ecu_registry WHERE ecu_id = ?",
        (ecu_id,)
    ).fetchone()

    if row is None or not row["active"]:
        result = ("REJECTED", "Unknown or inactive ECU identity", "UNAUTHORIZED_ECU")
    elif not verify_message(message, row["secret_key"]):
        result = ("REJECTED", "HMAC verification failed; message may be modified", "HMAC_FAILURE")
    elif sequence <= row["last_sequence"]:
        result = ("REJECTED", "Repeated or outdated sequence number", "REPLAY_DETECTED")
    else:
        conn.execute(
            "UPDATE ecu_registry SET last_sequence = ? WHERE ecu_id = ?",
            (sequence, ecu_id)
        )
        result = ("ACCEPTED", "Identity, HMAC and sequence verified", "VALID_MESSAGE")

    status, reason, event_type = result
    payload = {
        "ecu_id": ecu_id or "UNKNOWN",
        "rpm": message.get("rpm"),
        "temperature": message.get("temperature"),
        "throttle_position": message.get("throttle_position"),
        "vehicle_speed": message.get("vehicle_speed"),
        "sequence_number": sequence,
    }
    conn.commit()
    conn.close()

    # This prototype simulates reporting the security event to an OEM dashboard.
    log_event(
        ecu_id=payload["ecu_id"],
        event_type=event_type,
        status=status,
        reason=reason,
        payload=payload
    )
    return {"status": status, "reason": reason, "event_type": event_type,
            "timestamp": current_time(), "message": payload}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/dashboard")
def dashboard_data():
    conn = get_connection()
    events = conn.execute(
        "SELECT * FROM security_events ORDER BY id DESC LIMIT 30"
    ).fetchall()
    counts = conn.execute("""
        SELECT
          COUNT(*) AS total,
          SUM(CASE WHEN status='ACCEPTED' THEN 1 ELSE 0 END) AS accepted,
          SUM(CASE WHEN status='REJECTED' THEN 1 ELSE 0 END) AS rejected,
          SUM(CASE WHEN event_type='UNAUTHORIZED_ECU' THEN 1 ELSE 0 END) AS unauthorized,
          SUM(CASE WHEN event_type='HMAC_FAILURE' THEN 1 ELSE 0 END) AS hmac_failures,
          SUM(CASE WHEN event_type='REPLAY_DETECTED' THEN 1 ELSE 0 END) AS replay
        FROM security_events
    """).fetchone()
    latest = conn.execute(
        "SELECT * FROM security_events ORDER BY id DESC LIMIT 1"
    ).fetchone()
    conn.close()
    return jsonify({
        "counts": {k: (counts[k] or 0) for k in counts.keys()},
        "events": [dict(e) for e in events],
        "latest": dict(latest) if latest else None
    })

@app.route("/api/message", methods=["POST"])
def receive_message():
    message = request.get_json(silent=True) or {}
    required = ["ecu_id", "rpm", "temperature", "throttle_position",
                "vehicle_speed", "sequence_number", "tag"]
    if any(k not in message for k in required):
        return jsonify({"error": "Missing required message fields"}), 400
    return jsonify(process_message(message))

@app.route("/api/demo/<scenario>", methods=["POST"])
def demo(scenario):
    conn = get_connection()
    row = conn.execute(
        "SELECT secret_key, last_sequence FROM ecu_registry WHERE ecu_id = ?",
        (DEMO_ECU_ID,)
    ).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Demo ECU is not registered"}), 500

    seq = row["last_sequence"] + 1
    message = {
        "ecu_id": DEMO_ECU_ID,
        "rpm": 2500,
        "temperature": 85,
        "throttle_position": 45,
        "vehicle_speed": 60,
        "sequence_number": seq
    }

    if scenario == "valid":
        message["tag"] = sign_message(message, row["secret_key"])
    elif scenario == "tamper":
        message["tag"] = sign_message(message, row["secret_key"])
        message["rpm"] = 8000  # alter payload after signing
    elif scenario == "replay":
        # Reuse the last accepted sequence number; sign correctly to isolate replay detection.
        replay_seq = max(0, row["last_sequence"])
        message["sequence_number"] = replay_seq
        message["tag"] = sign_message(message, row["secret_key"])
    elif scenario == "fake":
        message["ecu_id"] = "UNKNOWN_ECU_999"
        message["tag"] = sign_message(message, row["secret_key"])
    else:
        return jsonify({"error": "Unknown demo scenario"}), 404

    return jsonify(process_message(message))

@app.route("/api/reset", methods=["POST"])
def reset_demo():
    conn = get_connection()
    conn.execute("DELETE FROM security_events")
    conn.execute("UPDATE ecu_registry SET last_sequence = 0 WHERE ecu_id = ?", (DEMO_ECU_ID,))
    conn.commit()
    conn.close()
    return jsonify({"status": "Demo reset"})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
