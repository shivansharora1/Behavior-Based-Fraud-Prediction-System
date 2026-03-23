from passlib.context import CryptContext
import random, datetime

# --- use argon2 instead of bcrypt ---
pwd_ctx = CryptContext(schemes=["argon2"], deprecated="auto")

def hash_password(password: str) -> str:
    if not password:
        raise ValueError("Password cannot be empty.")
    return pwd_ctx.hash(str(password))

def verify_password(password: str, hashed: str) -> bool:
    return pwd_ctx.verify(str(password), hashed)

def generate_otp_code(length=6):
    return "".join(str(random.randint(0,9)) for _ in range(length))

def otp_expiry_minutes(minutes=5):
    return datetime.datetime.utcnow() + datetime.timedelta(minutes=minutes)
