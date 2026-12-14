"""Test bot: writes every message it receives to $FROSTLINE_RECORD_PATH and does nothing.

Used by test_protocol.py to check that the engine's messages match protocol/*.schema.json.
"""

import json
import os
import sys

record = open(os.environ["FROSTLINE_RECORD_PATH"], "a", encoding="utf-8")  # noqa: SIM115

for line in sys.stdin:
    record.write(line)
    record.flush()
    message = json.loads(line)
    if message["type"] == "init":
        reply = {"type": "ready", "name": "recorder"}
    elif message["type"] == "turn":
        reply = {"turn": message["turn"], "orders": [], "spawn": False}
    else:
        break
    print(json.dumps(reply), flush=True)
