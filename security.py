import hashlib
import hmac
import json

def canonical_message(message):
    """Serialize only authenticated fields in a stable, deterministic format."""
    fields = {
        "ecu_id": message["ecu_id"],
        "rpm": message["rpm"],
        "temperature": message["temperature"],
        "throttle_position": message["throttle_position"],
        "vehicle_speed": message["vehicle_speed"],
        "sequence_number": message["sequence_number"],
    }
    return json.dumps(fields, sort_keys=True, separators=(",", ":")).encode("utf-8")

def sign_message(message, secret_key):
    key = secret_key.encode("utf-8") if isinstance(secret_key, str) else secret_key
    return hmac.new(key, canonical_message(message), hashlib.sha256).hexdigest()

def verify_message(message, secret_key):
    supplied = str(message.get("tag", ""))
    expected = sign_message(message, secret_key)
    return hmac.compare_digest(supplied, expected)
