# Small data generator to create synthetic genuine vs fraud sessions.
import json, random, time
from pathlib import Path
OUT = Path(__file__).resolve().parents[1] / "models" / "sample_sessions.jsonl"
OUT.parent.mkdir(parents=True, exist_ok=True)

def make_session(session_id, genuine=True):
    events = []
    t = time.time()
    n_keys = random.randint(30, 200) if genuine else random.randint(5, 40)
    for i in range(n_keys):
        ts = t + i* (random.uniform(0.08,0.25) if genuine else random.uniform(0.01,0.12))
        payload = {"key": random.choice(list("abcdefghijklmnopqrstuvwxyz0123456789")), "isPaste": False}
        events.append({"session_id": session_id, "event_type":"keystroke", "timestamp": ts, "payload": payload})
    if not genuine and random.random() < 0.6:
        events.insert(random.randint(0,len(events)), {"session_id": session_id, "event_type":"keystroke", "timestamp": t+0.5, "payload":{"key":"PASTE","isPaste":True}})
    for j in range(random.randint(20,200) if genuine else random.randint(0,40)):
        ts2 = t + random.random()* (n_keys * 0.1 + 1.0)
        events.append({"session_id": session_id, "event_type":"mousemove", "timestamp": ts2, "payload":{"x": random.randint(0,800), "y": random.randint(0,600)}})
    events = sorted(events, key=lambda x: x['timestamp'])
    return events

with open(OUT, "w") as f:
    for i in range(600):
        s = make_session(f"g_{i}", genuine=True)
        f.write(json.dumps({"label":"genuine","session":s}) + "\n")
    for i in range(200):
        s = make_session(f"f_{i}", genuine=False)
        f.write(json.dumps({"label":"fraud","session":s}) + "\n")
print('Wrote synthetic sample sessions to', OUT)
