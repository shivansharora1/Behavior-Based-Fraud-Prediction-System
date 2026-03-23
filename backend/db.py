# backend/db.py
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
import datetime
import json

BASE = declarative_base()

# SQLite file under models/
engine = create_engine("sqlite:///models/behaviour_auth.db", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class User(BASE):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    features_json = Column(Text, nullable=True)  # store JSON features
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class OTP(BASE):
    __tablename__ = "otps"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, index=True)
    code = Column(String)
    expires_at = Column(DateTime)
    used = Column(Boolean, default=False)

def init_db():
    BASE.metadata.create_all(bind=engine)

# helper to read/write feature JSON
def set_user_features(db_session, username, feature_dict):
    u = db_session.query(User).filter(User.username==username).first()
    if u:
        u.features_json = json.dumps(feature_dict)
        db_session.commit()

def get_user_features(db_session, username):
    u = db_session.query(User).filter(User.username==username).first()
    if u and u.features_json:
        return json.loads(u.features_json)
    return None
