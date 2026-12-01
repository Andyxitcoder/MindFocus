import os
import re
import uuid
import sqlite3
import time
from functools import wraps
from flask import Flask, render_template, request, jsonify, g, make_response

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "mente_em_foco.db")

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False

# Listas simples para demonstração. Em produção, precisam de revisão humana,
# testes e atualização para reduzir falsos positivos e falsos negativos.
OFFENSIVE_TERMS = {
    "idiota", "imbecil", " retardado", "burro", "babaca",
    " otario", "otário", "fdp", "desgraçado", " lixo"
}
RISK_PATTERNS = [
    r"\bn[aã]o quero mais viver\b",
    r"\bquero me machucar\b",
    r"\bestou pensando em me machucar\b",
    r"\bestou em perigo\b",
    r"\bn[aã]o estou seguro\b",
    r"\bn[aã]o estou segura\b",
    r"\bpreciso de ajuda urgente\b",
]

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS participants (
        token TEXT PRIMARY KEY,
        role TEXT NOT NULL CHECK(role IN ('student', 'listener')),
        room_id TEXT,
        status TEXT NOT NULL DEFAULT 'waiting',
        created_at INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        room_id TEXT NOT NULL,
        sender_token TEXT NOT NULL,
        body TEXT NOT NULL,
        risk INTEGER NOT NULL DEFAULT 0,
        created_at INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS journal (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        token TEXT NOT NULL,
        mood TEXT NOT NULL,
        note TEXT NOT NULL,
        created_at INTEGER NOT NULL,
        FOREIGN KEY(token) REFERENCES participants(token) ON DELETE CASCADE
    );
    CREATE INDEX IF NOT EXISTS idx_participants_queue ON participants(role, status, created_at);
    CREATE INDEX IF NOT EXISTS idx_messages_room ON messages(room_id, id);
    """)
    conn.commit()
    conn.close()

def current_token():
    token = request.cookies.get("mof_session")
    if token and re.fullmatch(r"[a-f0-9]{32}", token):
        return token
    return None

def participant_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = current_token()
        if not token:
            return jsonify({"error": "Sessão não encontrada. Entre novamente."}), 401
        person = db().execute(
            "SELECT * FROM participants WHERE token = ?", (token,)
        ).fetchone()
        if not person:
            return jsonify({"error": "Sua sessão terminou. Entre novamente."}), 401
        g.person = person
        return fn(*args, **kwargs)
    return wrapper

def normalize(text):
    return re.sub(r"\s+", " ", text.lower()).strip()

def contains_offense(text):
    normalized = normalize(text)
    words = set(re.findall(r"[a-záàâãéêíóôõúç]+", normalized))
    return bool(words.intersection({normalize(x) for x in OFFENSIVE_TERMS if x.strip()}))

def risk_detected(text):
    normalized = normalize(text)
    return any(re.search(pattern, normalized, re.IGNORECASE) for pattern in RISK_PATTERNS)

def match_waiting_user(token):
    conn = db()
    person = conn.execute("SELECT * FROM participants WHERE token = ?", (token,)).fetchone()
    if not person or person["status"] != "waiting":
        return
    other_role = "listener" if person["role"] == "student" else "student"
    other = conn.execute("""
        SELECT * FROM participants
        WHERE role = ? AND status = 'waiting' AND token != ?
        ORDER BY created_at ASC LIMIT 1
    """, (other_role, token)).fetchone()
    if other:
        room_id = uuid.uuid4().hex
        conn.execute(
            "UPDATE participants SET room_id = ?, status = 'connected' WHERE token IN (?, ?)",
            (room_id, token, other["token"])
        )
        conn.commit()

@app.get("/")
def index():
    return render_template("index.html")

@app.get("/api/me")
def me():
    token = current_token()
    if not token:
        return jsonify({"active": False})
    person = db().execute("SELECT * FROM participants WHERE token = ?", (token,)).fetchone()
    if not person:
        return jsonify({"active": False})
    return jsonify({
        "active": True,
        "role": person["role"],
        "status": person["status"],
        "connected": person["status"] == "connected"
    })

@app.post("/api/join")
def join():
    data = request.get_json(silent=True) or {}
    role = data.get("role")
    if role not in ("student", "listener"):
        return jsonify({"error": "Escolha uma modalidade válida."}), 400

    old_token = current_token()
    if old_token:
        old = db().execute("SELECT * FROM participants WHERE token = ?", (old_token,)).fetchone()
        if old:
            return jsonify({"error": "Já existe uma sessão ativa neste navegador. Encerre-a primeiro."}), 409

    token = uuid.uuid4().hex
    conn = db()
    conn.execute(
        "INSERT INTO participants(token, role, status, created_at) VALUES (?, ?, 'waiting', ?)",
        (token, role, int(time.time()))
    )
    conn.commit()
    response = make_response(jsonify({"ok": True, "status": "waiting"}))
    response.set_cookie(
        "mof_session", token, httponly=True, samesite="Lax",
        secure=request.is_secure, max_age=60 * 60 * 4
    )
    # Tenta parear imediatamente com alguém que esteja aguardando.
    match_waiting_user(token)
    return response

@app.get("/api/status")
@participant_required
def status():
    person = g.person
    if person["status"] == "waiting":
        match_waiting_user(person["token"])
        person = db().execute("SELECT * FROM participants WHERE token = ?", (person["token"],)).fetchone()
    return jsonify({
        "status": person["status"],
        "role": person["role"],
        "connected": person["status"] == "connected"
    })

@app.get("/api/messages")
@participant_required
def get_messages():
    person = g.person
    if person["status"] != "connected" or not person["room_id"]:
        return jsonify({"messages": []})
    rows = db().execute("""
        SELECT id, sender_token, body, risk, created_at
        FROM messages WHERE room_id = ? ORDER BY id ASC
    """, (person["room_id"],)).fetchall()
    return jsonify({"messages": [
        {"id": r["id"], "mine": r["sender_token"] == person["token"],
         "body": r["body"], "risk": bool(r["risk"]),
         "time": time.strftime("%H:%M", time.localtime(r["created_at"]))}
        for r in rows
    ]})

@app.post("/api/messages")
@participant_required
def send_message():
    person = g.person
    data = request.get_json(silent=True) or {}
    body = str(data.get("body", "")).strip()
    if not body:
        return jsonify({"error": "Digite uma mensagem."}), 400
    if len(body) > 1000:
        return jsonify({"error": "A mensagem deve ter no máximo 1000 caracteres."}), 400
    if person["status"] != "connected" or not person["room_id"]:
        return jsonify({"error": "Você ainda não está conectado a alguém."}), 409
    if contains_offense(body):
        return jsonify({"blocked": True, "error": "Mensagem não enviada: identificamos uma expressão ofensiva. Mantenha o respeito."}), 400

    conn = db()
    conn.execute(
        "INSERT INTO messages(room_id, sender_token, body, risk, created_at) VALUES (?, ?, ?, ?, ?)",
        (person["room_id"], person["token"], body, int(risk_detected(body)), int(time.time()))
    )
    conn.commit()
    return jsonify({"ok": True, "risk": risk_detected(body)})

@app.post("/api/journal")
@participant_required
def save_journal():
    data = request.get_json(silent=True) or {}
    mood = str(data.get("mood", "")).strip()
    note = str(data.get("note", "")).strip()[:1000]
    allowed = {"Feliz", "Tranquilo(a)", "Ansioso(a)", "Triste", "Frustrado(a)", "Sobrecarregado(a)", "Prefiro não dizer"}
    if mood not in allowed:
        return jsonify({"error": "Selecione uma emoção válida."}), 400
    db().execute(
        "INSERT INTO journal(token, mood, note, created_at) VALUES (?, ?, ?, ?)",
        (g.person["token"], mood, note, int(time.time()))
    )
    db().commit()
    return jsonify({"ok": True, "message": "Registro salvo temporariamente nesta sessão."})

@app.get("/api/journal")
@participant_required
def get_journal():
    rows = db().execute(
        "SELECT mood, note, created_at FROM journal WHERE token = ? ORDER BY id DESC",
        (g.person["token"],)
    ).fetchall()
    return jsonify({"entries": [
        {"mood": r["mood"], "note": r["note"],
         "time": time.strftime("%d/%m %H:%M", time.localtime(r["created_at"]))}
        for r in rows
    ]})

@app.post("/api/leave")
@participant_required
def leave():
    token = g.person["token"]
    person = g.person
    conn = db()
    if person["room_id"]:
        # O histórico da sala é apagado quando qualquer participante encerra o atendimento.
        conn.execute("DELETE FROM messages WHERE room_id = ?", (person["room_id"],))
        conn.execute("UPDATE participants SET status='ended' WHERE room_id = ?", (person["room_id"],))
        conn.execute("DELETE FROM participants WHERE room_id = ?", (person["room_id"],))
    else:
        conn.execute("DELETE FROM participants WHERE token = ?", (token,))
    conn.commit()
    response = make_response(jsonify({"ok": True}))
    response.delete_cookie("mof_session")
    return response

@app.after_request
def privacy_headers(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response

def cleanup_expired_sessions(max_age_seconds=4 * 60 * 60):
    """Remove sessões abandonadas há mais de quatro horas."""
    conn = sqlite3.connect(DB_PATH)
    cutoff = int(time.time()) - max_age_seconds
    conn.execute("DELETE FROM messages WHERE room_id IN (SELECT room_id FROM participants WHERE created_at < ? AND room_id IS NOT NULL)", (cutoff,))
    conn.execute("DELETE FROM participants WHERE created_at < ?", (cutoff,))
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    cleanup_expired_sessions()
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
