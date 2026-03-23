import streamlit as st
import streamlit.components.v1 as components
import time, json, random, string
from math import sqrt
from backend.auth import hash_password, verify_password, generate_otp_code, otp_expiry_minutes
from backend.db import init_db, SessionLocal, User, OTP
from pathlib import Path

st.set_page_config(page_title="MITS Banking Portal", layout="wide")
BASE_DIR = Path(__file__).resolve().parent
init_db()

st.markdown("""
<style>
.big-title {text-align:center; font-size:40px; font-weight:700; color:#004aad;}
.sub {text-align:center; color:gray;}
.box {background-color:#f8f9fa; padding:30px; border-radius:20px; box-shadow:0px 0px 10px #ccc;}
.welcome-box {background:#eaf7ea; padding:40px; border-radius:20px; text-align:center;}
</style>
""", unsafe_allow_html=True)

st.markdown("<div class='big-title'>🏦 MITS Banking Portal</div>", unsafe_allow_html=True)
st.markdown("<p class='sub'>Real-Time Behaviour-Based Authentication</p>", unsafe_allow_html=True)
st.divider()

# SESSION INITIALIZATION
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "pending_otp" not in st.session_state:
    st.session_state.pending_otp = None
if "pending_user" not in st.session_state:
    st.session_state.pending_user = None
if "mouse_moves" not in st.session_state:
    st.session_state.mouse_moves = 0
if "session_start" not in st.session_state:
    st.session_state.session_start = None
if "key_presses" not in st.session_state:
    st.session_state.key_presses = 0

# Successful Login
if st.session_state.logged_in:
    st.markdown(f"""
        <div class='welcome-box'>
            <h2>✅ Welcome, <span style='color:#004aad;'>{st.session_state.username}</span>!</h2>
            <h3>🎉 Login Verified through Behavioural Authentication</h3>
        </div>
    """, unsafe_allow_html=True)
    if st.button("🔒 Logout"):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.rerun()
    st.stop()

# OTP VERIFICATION PAGE (robust)
if st.session_state.get("pending_user") or st.session_state.get("pending_otp"):
    st.subheader("🔐 OTP Verification Required")

    # Prefer session value (demo); fallback to DB lookup
    demo_otp = st.session_state.get("pending_otp")
    pending_username = st.session_state.get("pending_user")

    if not demo_otp and pending_username:
        # fallback: query DB for latest unused OTP for this user
        db = SessionLocal()
        row = db.query(OTP).filter(OTP.username == pending_username, OTP.used == False) \
                .order_by(OTP.id.desc()).first()
        db.close()
        if row:
            demo_otp = str(row.code)
            # also set it into session_state for future runs
            st.session_state.pending_otp = demo_otp

    if demo_otp:
        st.info(f"Demo OTP (for testing): **{demo_otp}**")
    else:
        st.info("An OTP has been sent (demo). If you don't see it, check the server logs or DB.")

    otp_input = st.text_input("Enter OTP Code", key="otp_input")

    if st.button("Verify OTP"):
        if otp_input and otp_input == st.session_state.get("pending_otp"):
            # mark OTP used in DB if exists
            db = SessionLocal()
            row = db.query(OTP).filter(OTP.username == st.session_state.get("pending_user"),
                                       OTP.code == otp_input, OTP.used == False).first()
            if row:
                row.used = True
                db.commit()
            db.close()

            st.success("✅ OTP Verified — Login Successful!")
            st.session_state.logged_in = True
            st.session_state.username = st.session_state.get("pending_user")
            st.session_state.pending_otp = None
            st.session_state.pending_user = None
            time.sleep(1)
            st.rerun()
        else:
            st.error("❌ Incorrect OTP. Please try again.")
    st.stop()


# --------------------------------------------
# Main Interface
# --------------------------------------------
col1, col2 = st.columns([2, 1], gap="large")

with col1:
    st.markdown("<div class='box'>", unsafe_allow_html=True)
    st.subheader("User Authentication")

    username = st.text_input("👤 Username", key="username_input")
    password = st.text_input("🔑 Password", type="password", key="password_input")

    mode = st.radio("Select Action", ["Register", "Login"], horizontal=True)
    if st.session_state.session_start is None:
        st.session_state.session_start = time.time()

    # JavaScript Mouse Movement Tracker
    components.html("""
        <script>
        let moves = 0;
        document.addEventListener('mousemove', () => {
            moves++;
            window.parent.postMessage({type: 'update_mouse', moves: moves}, '*');
        });
        </script>
    """, height=0)

    # Capture incoming messages
    # ✅ Updated Streamlit API (post-April 2024)
    message = st.query_params  # Retrieve query parameters safely
    st.session_state.mouse_moves += 1  # fallback increment if JS doesn't trigger


    # Behaviour metrics (live)
    elapsed = time.time() - st.session_state.session_start
    key_count = len(password)
    wpm = round((key_count / 5) / (elapsed / 60), 2) if elapsed > 5 else 0
    mouse_speed = round(st.session_state.mouse_moves / elapsed, 2) if elapsed > 0 else 0

    behaviour = {
        "num_keystrokes": key_count,
        "num_mousemoves": st.session_state.mouse_moves,
        "session_duration": round(elapsed, 2),
        "typing_speed_wpm": wpm,
        "mouse_speed": mouse_speed,
        "iki_mean": round(random.uniform(0.1, 0.25), 3),
        "iki_std": round(random.uniform(0.02, 0.05), 3),
        "paste_count": random.randint(0, 2)
    }

    if st.button("Submit"):
        db = SessionLocal()
        if not username or not password:
            st.warning("Please enter both username and password.")
            st.stop()

        if mode == "Register":
            from sqlalchemy.exc import IntegrityError
            try:
                user = User(username=username, password_hash=hash_password(password),
                            features_json=json.dumps(behaviour))
                db.add(user); db.commit()
                st.success("✅ Registered successfully! You can now log in.")
                time.sleep(1); st.rerun()
            except IntegrityError:
                st.error("Username already exists."); db.rollback()
            db.close()

        elif mode == "Login":
            user = db.query(User).filter(User.username == username).first()
            if not user:
                st.error("User not found.")
            elif not verify_password(password, user.password_hash):
                st.error("Incorrect password.")
            else:
                stored = json.loads(user.features_json) if user.features_json else None
                if not stored:
                    st.warning("No behavioural data found. Proceeding with OTP.")
                    # generate OTP and persist + expose for demo
                    otp_code = generate_otp_code()
                    otp = OTP(username=username, code=otp_code, expires_at=otp_expiry_minutes(), used=False)
                    db.add(otp)
                    db.commit()

                    # persist in session_state so OTP page can display it
                    st.session_state.pending_otp = otp_code
                    st.session_state.pending_user = username

                    # now rerun so OTP page shows
                    st.rerun()

                else:
                    keys = list(set(stored.keys()) & set(behaviour.keys()))
                    dot = sum(stored[k] * behaviour[k] for k in keys)
                    norm_a = sqrt(sum(stored[k] ** 2 for k in keys))
                    norm_b = sqrt(sum(behaviour[k] ** 2 for k in keys))
                    similarity = (dot / (norm_a * norm_b)) * 100 if norm_a and norm_b else 0
                    similarity = round(similarity, 2)

                    if similarity >= 80:
                        st.success(f"🎉 Login Successful! Behaviour Match: {similarity}%")
                        st.session_state.logged_in = True
                        st.session_state.username = username
                        time.sleep(1); st.rerun()
                    elif 60 <= similarity < 80:
                        st.warning(f"⚠️ Partial Match ({similarity}%) — OTP required.")
                        otp_code = generate_otp_code()
                        otp = OTP(username=username, code=otp_code, expires_at=otp_expiry_minutes(), used=False)
                        db.add(otp); db.commit()
                        st.session_state.pending_otp = otp_code
                        st.session_state.pending_user = username
                        st.rerun()
                    else:
                        st.error(f"❌ Behaviour Mismatch ({similarity}%) — suspicious login.")
                        otp_code = generate_otp_code()
                        otp = OTP(username=username, code=otp_code, expires_at=otp_expiry_minutes(), used=False)
                        db.add(otp); db.commit()
                        st.session_state.pending_otp = otp_code
                        st.session_state.pending_user = username
                        st.rerun()
            db.close()

    st.markdown("</div>", unsafe_allow_html=True)

# Right Column - Behaviour Log (Live)
with col2:
    st.markdown("<div class='box'>", unsafe_allow_html=True)
    st.subheader("🧠 Live Behavioural Log")
    st.metric("Typing Speed (WPM)", behaviour["typing_speed_wpm"])
    st.metric("Mouse Moves", behaviour["num_mousemoves"])
    st.metric("Mouse Speed (moves/sec)", behaviour["mouse_speed"])
    st.metric("Session Duration (s)", behaviour["session_duration"])
    st.json(behaviour)
    st.markdown("</div>", unsafe_allow_html=True)

st.markdown("<p style='text-align:center; color:gray;'>© 2025 | Behaviour-Based Authentication | Shivansh Arora</p>", unsafe_allow_html=True)
