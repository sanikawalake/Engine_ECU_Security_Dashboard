# Engine ECU Secure Authentication & OEM Threat Monitoring Prototype

A beginner-friendly **software simulation** of one Engine ECU, a security gateway,
and a local manufacturer (OEM) monitoring dashboard.

## What it demonstrates

- One virtual Engine ECU sends RPM, temperature, throttle, speed and sequence number.
- The receiver checks whether the ECU is registered and active.
- HMAC-SHA256 checks message authenticity and integrity.
- A persistent sequence number detects replayed or outdated messages.
- Every accepted/rejected event is recorded in SQLite and displayed on the OEM dashboard.
- A vehicle-owner warning panel is included as a secondary view.

## Important scope and safety notes

This is an educational **simulation**, not software ready to install in a real vehicle.
The OEM dashboard is local and simulated; it does not transmit data to an actual vehicle
manufacturer. No real ECU or CAN bus is connected. Do not connect this prototype to a
running vehicle or send commands to vehicle networks.

The demo key in `database.py` is public and for demonstration only. A real product needs
secure unique key provisioning/storage, authenticated encrypted transport to the OEM,
vehicle identity/access controls, privacy controls, secure updates, and automotive safety
validation.

HMAC authenticates/integrity-protects the message; it does not encrypt it. Classical CAN
frames carry at most 8 data bytes, so a 32-byte HMAC tag needs a defined secure transport
or fragmentation scheme in a real CAN implementation. This prototype authenticates a
complete application-level JSON message instead.

## Run on Windows

1. Install Python 3.10 or newer.
2. Extract the ZIP folder.
3. Open Command Prompt in the extracted folder.
4. Create a virtual environment (recommended):

   ```bash
   py -m venv .venv
   .venv\\Scripts\\activate
   ```

5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Start the application:

   ```bash
   python app.py
   ```

7. Open this address in your browser:

   https://engine-ecu-security-dashboard.onrender.com

## Run on macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000

## Demo buttons

- **Valid message**: correctly signed, new sequence; should be accepted.
- **Tampered message**: payload changed after signing; HMAC should fail.
- **Replay attack**: reuses the last accepted sequence; should be rejected.
- **Fake ECU**: sends an unregistered ECU ID; should be rejected.
- **Reset demo**: clears event history and resets the sequence counter.

Use Valid message first, then Tampered, Replay, and Fake ECU. Refresh is automatic.

## Project structure

- `app.py` – Flask server, verification flow, API and dashboard routes
- `security.py` – canonical message format and HMAC-SHA256
- `database.py` – SQLite registry and event history
- `engine_ecu_simulator.py` – optional standalone message generator
- `templates/index.html` – dashboard interface
- `static/style.css` – dashboard styling
- `static/app.js` – demo buttons and live dashboard refresh
- `engine_ecu.db` – created automatically on first run

## API

`POST /api/message` accepts JSON containing:
`ecu_id`, `rpm`, `temperature`, `throttle_position`, `vehicle_speed`,
`sequence_number`, and `tag`.

The `tag` is the hexadecimal HMAC-SHA256 of the canonical message fields.
