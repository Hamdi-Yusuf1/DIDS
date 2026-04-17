# ================================================================
#  DIDS — Digital Impersonation & Identity Abuse Detection System
#  FILE    : backend/app.py
#  INSTALL : pip install flask flask-cors
#  RUN     : python3 app.py
# ================================================================

import re
import hashlib
import time
import secrets
from datetime import date, datetime
from functools import wraps
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
app.config["SECRET_KEY"] = "dids-secret-2024"

# Allow frontend (any port) to talk to backend
CORS(app)

# ================================================================
#  IN-MEMORY DATABASE
#  Simulates three database tables:
#    _users    — registered system users
#    _sessions — active login tokens
#    _cases    — impersonation detection cases
# ================================================================

_users    = []
_sessions = []
_cases    = []
_user_seq = [1]
_case_seq = [1]

# ----------------------------------------------------------------
#  Password helpers
# ----------------------------------------------------------------
def hash_password(pwd):
    return hashlib.sha256(("dids2024" + pwd).encode()).hexdigest()

def verify_password(pwd, hashed):
    return hash_password(pwd) == hashed

# ----------------------------------------------------------------
#  Session / token helpers
# ----------------------------------------------------------------
def create_token(user_id):
    token = secrets.token_hex(32)
    _sessions.append({
        "token":      token,
        "user_id":    user_id,
        "expires_at": time.time() + 86400   # 24 hours
    })
    return token

def get_user_from_token(token):
    for s in _sessions:
        if s["token"] == token and s["expires_at"] > time.time():
            return find_user_by_id(s["user_id"])
    return None

def delete_token(token):
    global _sessions
    _sessions = [s for s in _sessions if s["token"] != token]

# ----------------------------------------------------------------
#  User helpers
# ----------------------------------------------------------------
def create_user(full_name, username, email, password_hash,
                role="User", department="General"):
    user = {
        "id":            _user_seq[0],
        "full_name":     full_name,
        "username":      username.strip().lower(),
        "email":         email.strip().lower(),
        "password_hash": password_hash,
        "role":          role,
        "department":    department,
        "created_at":    date.today().isoformat(),
        "is_active":     True,
    }
    _users.append(user)
    _user_seq[0] += 1
    return safe_user(user)

def find_user_by_username(username):
    return next(
        (u for u in _users if u["username"] == username.strip().lower()),
        None
    )

def find_user_by_id(uid):
    return next((u for u in _users if u["id"] == uid), None)

def get_all_users():
    return [safe_user(u) for u in _users]

def update_role(uid, role):
    for u in _users:
        if u["id"] == uid:
            u["role"] = role
            return safe_user(u)
    return None

def remove_user(uid):
    global _users
    before = len(_users)
    _users = [u for u in _users if u["id"] != uid]
    return len(_users) < before

def safe_user(u):
    # Never send password hash to frontend
    return {k: v for k, v in u.items() if k != "password_hash"}

# ----------------------------------------------------------------
#  Case helpers
# ----------------------------------------------------------------
def create_case(profile_a, profile_b, platform,
                u_score, i_score, t_score, overall,
                risk, notes, analyst_id):
    cid  = f"DIDS-{str(_case_seq[0]).zfill(3)}"
    case = {
        "id":          cid,
        "profile_a":   profile_a,
        "profile_b":   profile_b,
        "platform":    platform,
        "u_score":     u_score,
        "i_score":     i_score,
        "t_score":     t_score,
        "overall":     overall,
        "risk":        risk,
        "status":      "Open",
        "notes":       notes or "",
        "analyst_id":  analyst_id,
        "created_at":  datetime.now().strftime("%Y-%m-%d"),
    }
    _cases.append(case)
    _case_seq[0] += 1
    return case

def get_all_cases():
    return sorted(_cases, key=lambda c: c["created_at"], reverse=True)

def find_case(cid):
    return next((c for c in _cases if c["id"] == cid), None)

def set_case_status(cid, status):
    for c in _cases:
        if c["id"] == cid:
            c["status"] = status
            return c
    return None

def remove_case(cid):
    global _cases
    before = len(_cases)
    _cases = [c for c in _cases if c["id"] != cid]
    return len(_cases) < before

# ----------------------------------------------------------------
#  Seed demo data
# ----------------------------------------------------------------
def seed():
    create_user("Hamdi Yusuf", "admin",    "admin@dids.ac.ke",
                hash_password("admin123"),   "Administrator", "ICT Department")
    create_user("James Kariuki",    "analyst1", "analyst@dids.ac.ke",
                hash_password("analyst123"), "Analyst",       "Cybersecurity Unit")
    create_user("Mary Wanjiku",     "user1",    "user@dids.ac.ke",
                hash_password("user123"),    "User",          "General")

    demo_cases = [
        ("john_smith99",   "john_smith_99",      "Twitter",   92, 87, 78, 86, "high",
         "Strong username + image similarity. Duplicate bio detected.", 2),
        ("tech_writer_ke", "techwriterke01",     "LinkedIn",  65, 40, 71, 58, "medium",
         "Partial bio overlap. Account under monitoring.", 2),
        ("sarah_jones",    "sarahjones_real",    "Instagram", 88, 92, 85, 88, "high",
         "Near-identical profile image. Account flagged to platform.", 1),
        ("dev_central",    "dev_central2",       "GitHub",    34, 22, 41, 32, "low",
         "Low similarity across all vectors. Likely unrelated.", 2),
        ("mark_brown",     "markbrown_official", "Facebook",  71, 58, 63, 64, "medium",
         "Moderate text similarity. Further investigation needed.", 1),
        ("prof_david_k",   "david_k_prof",       "Twitter",   79, 84, 72, 78, "high",
         "High image similarity. Username reversal pattern detected.", 2),
    ]
    for d in demo_cases:
        create_case(*d)

    print("[DB] Seeded 3 users and 6 demo cases.")

# ================================================================
#  AUTH MIDDLEWARE
# ================================================================

ROLE_RANK = {"User": 1, "Analyst": 2, "Administrator": 3}

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify({"error": "Login required."}), 401
        user = get_user_from_token(header[7:])
        if not user:
            return jsonify({"error": "Session expired. Please log in again."}), 401
        return f(user, *args, **kwargs)
    return wrapper

def role_required(min_role):
    def decorator(f):
        @wraps(f)
        def wrapper(current_user, *args, **kwargs):
            if ROLE_RANK.get(current_user["role"], 0) < ROLE_RANK.get(min_role, 99):
                return jsonify({"error": f"Access denied. Requires {min_role} role."}), 403
            return f(current_user, *args, **kwargs)
        return wrapper
    return decorator

# ================================================================
#  AUTH ROUTES
# ================================================================

@app.route("/api/auth/register", methods=["POST"])
def register():
    d          = request.get_json(silent=True) or {}
    full_name  = (d.get("fullName")   or "").strip()
    username   = (d.get("username")   or "").strip()
    email      = (d.get("email")      or "").strip()
    password   = (d.get("password")   or "").strip()
    role       = (d.get("role")       or "User").strip()
    department = (d.get("department") or "General").strip()

    # Validate
    if not all([full_name, username, email, password]):
        return jsonify({"error": "Full name, username, email and password are all required."}), 400
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long."}), 400
    if len(username) < 3:
        return jsonify({"error": "Username must be at least 3 characters long."}), 400
    if find_user_by_username(username):
        return jsonify({"error": "That username is already taken. Please choose another."}), 409

    # Only allow User or Analyst on self-registration
    safe_role = role if role in ("User", "Analyst") else "User"

    user  = create_user(full_name, username, email,
                        hash_password(password), safe_role, department)
    token = create_token(user["id"])

    return jsonify({
        "message": "Account created successfully.",
        "user":    user,
        "token":   token
    }), 201


@app.route("/api/auth/login", methods=["POST"])
def login():
    d        = request.get_json(silent=True) or {}
    username = (d.get("username") or "").strip()
    password = (d.get("password") or "").strip()

    if not username or not password:
        return jsonify({"error": "Username and password are required."}), 400

    record = find_user_by_username(username)
    if not record or not verify_password(password, record["password_hash"]):
        return jsonify({"error": "Incorrect username or password."}), 401
    if not record.get("is_active", True):
        return jsonify({"error": "Account has been deactivated. Contact an administrator."}), 403

    token = create_token(record["id"])
    user  = safe_user(record)

    return jsonify({
        "message": f"Welcome back, {user['full_name']}.",
        "user":    user,
        "token":   token
    }), 200


@app.route("/api/auth/logout", methods=["POST"])
@login_required
def logout(current_user):
    delete_token(request.headers["Authorization"][7:])
    return jsonify({"message": "Logged out successfully."}), 200


@app.route("/api/auth/me", methods=["GET"])
@login_required
def me(current_user):
    return jsonify({"user": current_user}), 200

# ================================================================
#  USER MANAGEMENT ROUTES  (Administrator only)
# ================================================================

@app.route("/api/users", methods=["GET"])
@login_required
@role_required("Administrator")
def list_users(current_user):
    return jsonify({"users": get_all_users()}), 200


@app.route("/api/users/<int:uid>/role", methods=["PUT"])
@login_required
@role_required("Administrator")
def change_role(current_user, uid):
    d    = request.get_json(silent=True) or {}
    role = (d.get("role") or "").strip()
    if role not in ("Administrator", "Analyst", "User"):
        return jsonify({"error": "Role must be Administrator, Analyst, or User."}), 400
    updated = update_role(uid, role)
    if not updated:
        return jsonify({"error": "User not found."}), 404
    return jsonify({"message": "Role updated.", "user": updated}), 200


@app.route("/api/users/<int:uid>", methods=["DELETE"])
@login_required
@role_required("Administrator")
def delete_user_route(current_user, uid):
    if uid == current_user["id"]:
        return jsonify({"error": "You cannot delete your own account."}), 400
    if not remove_user(uid):
        return jsonify({"error": "User not found."}), 404
    return jsonify({"message": "User deleted."}), 200

# ================================================================
#  CASE ROUTES
# ================================================================

@app.route("/api/cases", methods=["GET"])
@login_required
def list_cases(current_user):
    return jsonify({"cases": get_all_cases()}), 200


@app.route("/api/cases/<cid>", methods=["GET"])
@login_required
def get_case_route(current_user, cid):
    case = find_case(cid)
    if not case:
        return jsonify({"error": "Case not found."}), 404
    return jsonify({"case": case}), 200


@app.route("/api/cases", methods=["POST"])
@login_required
@role_required("Analyst")
def save_case(current_user):
    d = request.get_json(silent=True) or {}
    needed = ["profileA", "profileB", "platform",
              "uScore", "iScore", "tScore", "overall", "risk"]
    missing = [k for k in needed if k not in d]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    case = create_case(
        d["profileA"], d["profileB"], d["platform"],
        int(d["uScore"]), int(d["iScore"]), int(d["tScore"]),
        int(d["overall"]), d["risk"],
        d.get("notes", ""), current_user["id"]
    )
    return jsonify({"message": "Case saved.", "case": case}), 201


@app.route("/api/cases/<cid>/status", methods=["PUT"])
@login_required
@role_required("Analyst")
def update_status(current_user, cid):
    d      = request.get_json(silent=True) or {}
    status = (d.get("status") or "").strip()
    valid  = ("Open", "Monitoring", "Escalated", "Reported", "Resolved")
    if status not in valid:
        return jsonify({"error": f"Status must be one of: {', '.join(valid)}"}), 400
    updated = set_case_status(cid, status)
    if not updated:
        return jsonify({"error": "Case not found."}), 404
    return jsonify({"message": "Status updated.", "case": updated}), 200


@app.route("/api/cases/<cid>", methods=["DELETE"])
@login_required
@role_required("Administrator")
def delete_case_route(current_user, cid):
    if not remove_case(cid):
        return jsonify({"error": "Case not found."}), 404
    return jsonify({"message": "Case deleted."}), 200

# ================================================================
#  ANALYSIS ENGINE
# ================================================================

def score_username(a, b):
    """Character-level similarity with substring bonus."""
    a = re.sub(r"[^a-z0-9]", "", a.lower())
    b = re.sub(r"[^a-z0-9]", "", b.lower())
    if not a or not b:
        return 0
    if a == b:
        return 100
    short, long_ = (a, b) if len(a) <= len(b) else (b, a)
    shared = sum(1 for ch in short if ch in long_)
    score  = round(shared / len(long_) * 100)
    if short in long_ or long_ in short:
        score = min(100, score + 20)
    return score


def score_text(a, b):
    """Jaccard similarity on meaningful words."""
    if not a or not b:
        return 5
    stop = {"the", "a", "an", "is", "in", "on", "at", "to",
            "of", "and", "or", "for", "with", "this", "that"}
    def words(t):
        return set(w for w in re.findall(r"[a-z]+", t.lower())
                   if len(w) > 3 and w not in stop)
    wa, wb = words(a), words(b)
    if not wa or not wb:
        return 5
    inter = wa & wb
    union = wa | wb
    return min(99, round(len(inter) / len(union) * 100) + (8 if inter else 0))


def score_image(img_a, img_b):
    """Simulated image similarity (CNN embeddings in production)."""
    import random
    random.seed(42)
    return random.randint(58, 90) if (img_a and img_b) else random.randint(5, 32)


def classify(score):
    return "high" if score >= 75 else "medium" if score >= 45 else "low"


def recommendations(risk):
    if risk == "high":
        return [
            {"text": "Immediately escalate to platform trust & safety team",            "priority": "Critical"},
            {"text": "Initiate formal identity verification for both profiles",          "priority": "Critical"},
            {"text": "Notify legitimate account holder of suspected impersonation",      "priority": "High"},
            {"text": "Preserve all evidence — screenshots, timestamps, and metadata",   "priority": "High"},
            {"text": "Suspend suspected account pending investigation outcome",          "priority": "High"},
        ]
    if risk == "medium":
        return [
            {"text": "Place both accounts under active monitoring for 30 days",         "priority": "Medium"},
            {"text": "Request voluntary identity verification from suspected profile",   "priority": "Medium"},
            {"text": "Cross-reference account activity logs and posting patterns",      "priority": "Medium"},
            {"text": "Log all findings in DIDS for audit trail purposes",               "priority": "Low"},
        ]
    return [
        {"text": "Log case for periodic review — no immediate action required",         "priority": "Low"},
        {"text": "Continue passive monitoring on a 90-day review cycle",                "priority": "Low"},
        {"text": "Close case if no new similarity indicators emerge in 90 days",        "priority": "Low"},
    ]


@app.route("/api/analysis/run", methods=["POST"])
@login_required
@role_required("Analyst")
def run_analysis(current_user):
    d         = request.get_json(silent=True) or {}
    profile_a = (d.get("profileA") or "").strip()
    profile_b = (d.get("profileB") or "").strip()
    platform  = (d.get("platform") or "Other").strip()
    desc_a    = (d.get("descA")    or "").strip()
    desc_b    = (d.get("descB")    or "").strip()
    img_a     = bool(d.get("imgAProvided"))
    img_b     = bool(d.get("imgBProvided"))

    if not profile_a or not profile_b:
        return jsonify({"error": "Both profile usernames are required."}), 400

    u = score_username(profile_a, profile_b)
    t = score_text(desc_a, desc_b)
    i = score_image(img_a, img_b)
    overall = round(u * 0.35 + i * 0.40 + t * 0.25)
    risk    = classify(overall)

    return jsonify({
        "profileA":        profile_a,
        "profileB":        profile_b,
        "platform":        platform,
        "uScore":          u,
        "iScore":          i,
        "tScore":          t,
        "overall":         overall,
        "risk":            risk,
        "recommendations": recommendations(risk),
        "analystId":       current_user["id"],
        "analystName":     current_user["full_name"],
    }), 200

# ================================================================
#  HEALTH CHECK
# ================================================================

@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "system": "DIDS v1.0",
                    "users": len(_users), "cases": len(_cases)}), 200

# ================================================================
#  START SERVER
# ================================================================

if __name__ == "__main__":
    seed()
    print("=" * 52)
    print("  DIDS Backend  →  http://127.0.0.1:5000")
    print("  Health check  →  http://127.0.0.1:5000/api/health")
    print("=" * 52)
    app.run(debug=True, port=5000)