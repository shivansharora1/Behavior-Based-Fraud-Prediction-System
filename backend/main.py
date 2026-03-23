# backend/main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from pathlib import Path
import time, json, datetime
from backend.utils import extract_features_from_session
from backend.db import init_db, SessionLocal, User, OTP, set_user_features, get_user_features
from backend.auth import hash_password, verify_password, generate_otp_code, otp_expiry_minutes
from sqlalchemy.exc import IntegrityError

app = FastAPI()
BASE_PATH = Path(__file__).resolve().parents[1]
DATA_PATH = BASE_PATH / "models" / "collected_events.jsonl"
DB_PATH = BASE_PATH / "models" / "behaviour_auth.db"
DATA_PATH.parent.mkdir(parents=True, exist_ok=True)

# initialize DB
init_db()

class Event(BaseModel):
    session_id: str
    user_id: str | None = None
    event_type: str
    timestamp: float
    payload: dict

class SessionCompleteRequest(BaseModel):
    session_id: str
    username: str
    password: str
    action: str  # "register" or "login"

class VerifyOTPRequest(BaseModel):
    username: str
    code: str

@app.post("/ingest")
async def ingest(event: Event):
    with open(DATA_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(event.dict()) + "\n")
    return {"status":"ok", "received": event.event_type}

@app.get("/health")
def health():
    return {"status":"healthy", "time": time.time()}

def read_events_for_session(session_id: str):
    # read collected_events.jsonl and filter by session_id
    if not DATA_PATH.exists():
        return []
    events = []
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        for line in f:
            try:
                obj = json.loads(line)
            except:
                continue
            if obj.get("session_id") == session_id:
                events.append(obj)
    # sort by timestamp
    events = sorted(events, key=lambda x: x.get("timestamp", 0.0))
    return events

def feature_distance(a: dict, b: dict):
    # simple Euclidean distance on a common subset of numeric features
    keys = ["num_keystrokes","num_mousemoves","num_clicks",
            "iki_mean","iki_std","iki_median",
            "paste_count","mouse_move_mean_step","mouse_move_std_step","session_duration"]
    s = 0.0
    n = 0
    for k in keys:
        va = float(a.get(k, 0.0))
        vb = float(b.get(k, 0.0))
        s += (va - vb)**2
        n += 1
    import math
    return math.sqrt(s)/ (n**0.5)  # normalized Euclidean

# threshold for "same user" vs impersonator. Tune this based on dataset (experimentally)
DISTANCE_THRESHOLD = 1.0

@app.post("/session_complete")
def session_complete(req: SessionCompleteRequest):
    # read events for this session
    session_events = read_events_for_session(req.session_id)
    if not session_events:
        raise HTTPException(status_code=400, detail="No events for session")

    # extract features
    features = extract_features_from_session(session_events)

    db = SessionLocal()
    if req.action == "register":
        # create user with hashed password and store features
        try:
            user = User(username=req.username, password_hash=hash_password(req.password), features_json=json.dumps(features))
            db.add(user)
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(status_code=400, detail="Username already exists")
        finally:
            db.close()
        return {"status":"registered", "username": req.username}

    elif req.action == "login":
        user = db.query(User).filter(User.username==req.username).first()
        if not user:
            db.close()
            raise HTTPException(status_code=400, detail="Username not found")

        # verify password first (basic auth)
        if not verify_password(req.password, user.password_hash):
            db.close()
            raise HTTPException(status_code=401, detail="Invalid credentials")

        stored_features = json.loads(user.features_json) if user.features_json else None
        if not stored_features:
            # no profile features exist (force OTP / treat as new profile)
            # generate OTP
            code = generate_otp_code()
            otp = OTP(username=req.username, code=code, expires_at=otp_expiry_minutes(), used=False)
            db.add(otp); db.commit()
            db.close()
            # In production, send OTP to user via SMS/email. For demo return code (or log).
            return {"status":"require_otp", "reason":"no profile", "otp_demo_code": code}
        # compare features
        dist = feature_distance(features, stored_features)
        db.close()
        if dist > DISTANCE_THRESHOLD:
            # require OTP
            db = SessionLocal()
            code = generate_otp_code()
            otp = OTP(username=req.username, code=code, expires_at=otp_expiry_minutes(), used=False)
            db.add(otp); db.commit(); db.close()
            return {"status":"require_otp", "distance": dist, "otp_demo_code": code}
        else:
            # success — behavioral match
            return {"status":"ok", "distance": dist}

    else:
        db.close()
        raise HTTPException(status_code=400, detail="Unknown action")
    
@app.post("/verify_otp")
def verify_otp(req: VerifyOTPRequest):
    db = SessionLocal()
    otp = db.query(OTP).filter(OTP.username==req.username, OTP.code==req.code, OTP.used==False).order_by(OTP.id.desc()).first()
    if not otp:
        db.close()
        raise HTTPException(status_code=400, detail="Invalid OTP")
    if otp.expires_at < datetime.datetime.utcnow():
        db.close()
        raise HTTPException(status_code=400, detail="OTP expired")
    otp.used = True
    db.commit()
    db.close()
    return {"status":"ok"}
