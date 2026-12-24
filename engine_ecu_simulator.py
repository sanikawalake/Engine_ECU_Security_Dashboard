"""Standalone message generator for the single simulated Engine ECU."""
from database import DEMO_SECRET
from security import sign_message
import json
import time

sequence = 1
while True:
    message = {
        "ecu_id": "ENGINE_ECU_001",
        "rpm": 2500,
        "temperature": 85,
        "throttle_position": 45,
        "vehicle_speed": 60,
        "sequence_number": sequence,
    }
    message["tag"] = sign_message(message, DEMO_SECRET)
    print(json.dumps(message, indent=2))
    print("Send this JSON to POST http://127.0.0.1:5000/api/message")
    sequence += 1
    time.sleep(2)
