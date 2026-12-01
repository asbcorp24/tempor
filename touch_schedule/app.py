"""Standalone touch-screen college timetable server."""
import json
import os
import secrets
import sqlite3
import sys
import shutil
import subprocess
import threading
import time
import urllib.request
from datetime import date
from pathlib import Path
from flask import Flask, jsonify, render_template, request, redirect, session, url_for
from werkzeug.utils import secure_filename
from importer import parse_workbook

FROZEN = getattr(sys, "frozen", False)
ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
APP_DIR = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent
DATA = Path(os.environ.get("TOUCH_SCHEDULE_DATA", str(APP_DIR / "touch_schedule_data" if FROZEN else ROOT / "data")))
DATA.mkdir(parents=True, exist_ok=True)
DB = DATA / "schedule.sqlite3"

# The administrator password is kept in a local text file, never committed to Git.
PASSWORD_FILE = Path(os.environ.get("TOUCH_SCHEDULE_PASSWORD_FILE", str(APP_DIR / "admin_password.txt")))
def load_admin_password():
    env_password = os.environ.get("TOUCH_SCHEDULE_ADMIN_PASSWORD", "").strip()
    if env_password:
        return env_password
    if not PASSWORD_FILE.exists() or not PASSWORD_FILE.read_text(encoding="utf-8").strip():
        generated = secrets.token_urlsafe(24)
        PASSWORD_FILE.write_text(generated + "\n", encoding="utf-8")
        try:
            PASSWORD_FILE.chmod(0o600)
        except OSError:
            pass
        print("\n[Touch Schedule] Создан файл пароля администратора:")
        print(f"  {PASSWORD_FILE}")
        print("Сохраните пароль из этого файла и при необходимости замените его своим.\n")
    return PASSWORD_FILE.read_text(encoding="utf-8").strip()

PASSWORD = load_admin_password()
app = Flask(__name__, template_folder=str(ROOT / "templates"))
app.secret_key = os.environ.get("TOUCH_SCHEDULE_SESSION_KEY", secrets.token_hex(32))
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024

def database():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE IF NOT EXISTS weeks (start TEXT PRIMARY KEY, end TEXT NOT NULL, content TEXT NOT NULL, filename TEXT NOT NULL, imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY,value TEXT NOT NULL)")
    con.commit()
    return con

def get_setting(key, default):
    with database() as con:
        row = con.execute("SELECT value FROM settings WHERE name=?", (key,)).fetchone()
    return json.loads(row["value"]) if row else default

def get_week(start=None):
    with database() as con:
        if start:
            row = con.execute("SELECT content FROM weeks WHERE start=?", (start,)).fetchone()
        else:
            today = date.today().isoformat()
            row = con.execute("SELECT content FROM weeks WHERE start<=? AND end>=? ORDER BY start DESC LIMIT 1", (today, today)).fetchone()
            if not row:
                row = con.execute("SELECT content FROM weeks WHERE start>? ORDER BY start LIMIT 1", (today,)).fetchone()
            if not row:
                row = con.execute("SELECT content FROM weeks ORDER BY start DESC LIMIT 1").fetchone()
    return json.loads(row["content"]) if row else None

def authorized():
    return bool(PASSWORD) and session.get("admin") is True

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/api/schedule")
def schedule():
    weekly = get_week(request.args.get("week"))
    with database() as con:
        weeks = [dict(r) for r in con.execute("SELECT start,end,filename,imported_at FROM weeks ORDER BY start DESC")]
    return jsonify({"schedule": weekly, "weeks": weeks, "settings": {
        "page_seconds": get_setting("page_seconds", 12),
        "idle_seconds": get_setting("idle_seconds", 60),
        "group_count": get_setting("group_count", 4),
        "show_teachers": get_setting("show_teachers", False)}})

@app.get("/teachers")
def teachers():
    return render_template("teachers.html")

@app.get("/admin")
def admin():
    return render_template("admin.html", authorized=authorized(), configured=bool(PASSWORD))

@app.post("/admin/login")
def login():
    if PASSWORD and secrets.compare_digest(request.form.get("password", ""), PASSWORD):
        session["admin"] = True
    return redirect(url_for("admin"))

@app.post("/admin/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.post("/admin/upload")
def upload():
    if not authorized():
        return jsonify(error="Требуется авторизация администратора"), 403
    file = request.files.get("file")
    if not file or not file.filename.lower().endswith((".xlsx", ".xls")):
        return jsonify(error="Выберите файл .xls или .xlsx"), 400
    try:
        parsed = parse_workbook(file.read())
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    name = secure_filename(file.filename) or "schedule.xlsx"
    with database() as con:
        con.execute("INSERT INTO weeks(start,end,content,filename) VALUES(?,?,?,?) ON CONFLICT(start) DO UPDATE SET end=excluded.end,content=excluded.content,filename=excluded.filename,imported_at=CURRENT_TIMESTAMP", (
            parsed["start"], parsed["end"], json.dumps(parsed, ensure_ascii=False), name))
    return jsonify(ok=True, start=parsed["start"], end=parsed["end"], groups=len(parsed["groups"]))

@app.post("/admin/settings")
def settings():
    if not authorized():
        return jsonify(error="Требуется авторизация администратора"), 403
    payload = request.get_json(silent=True) or {}
    limits = {"page_seconds": (5, 120), "idle_seconds": (15, 600), "group_count": (1, 8)}
    pairs = []
    for key, (lo, hi) in limits.items():
        if key in payload:
            try:
                value = int(payload[key])
            except (TypeError, ValueError):
                return jsonify(error="Неверное значение " + key), 400
            if value < lo or value > hi:
                return jsonify(error="Вне диапазона: " + key), 400
            pairs.append((key, json.dumps(value)))
    if "show_teachers" in payload:
        pairs.append(("show_teachers", json.dumps(payload["show_teachers"] is True)))
    with database() as con:
        con.executemany("INSERT INTO settings(name,value) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", pairs)
    return jsonify(ok=True)

@app.get("/health")
def health():
    return jsonify(ok=True)

def open_kiosk_when_ready(url):
    for _ in range(60):
        try:
            with urllib.request.urlopen(url + "health", timeout=2) as response:
                if response.status == 200:
                    break
        except Exception:
            time.sleep(1)
    else:
        print("[Touch Schedule] Сервер не ответил, браузер не запущен.")
        return

    candidates = [
        shutil.which("msedge"),
        os.path.join(os.environ.get("PROGRAMFILES(X86)", ""), "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(os.environ.get("PROGRAMFILES", ""), "Microsoft", "Edge", "Application", "msedge.exe"),
        shutil.which("chrome"),
        os.path.join(os.environ.get("PROGRAMFILES", ""), "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("PROGRAMFILES(X86)", ""), "Google", "Chrome", "Application", "chrome.exe"),
    ]
    browser = next((p for p in candidates if p and os.path.isfile(p)), None)
    if browser:
        args = [browser, "--kiosk", url, "--no-first-run"]
        if "msedge" in os.path.basename(browser).lower():
            args.insert(2, "--edge-kiosk-type=fullscreen")
        subprocess.Popen(args, close_fds=True)
    else:
        import webbrowser
        webbrowser.open(url)


if __name__ == "__main__":
    host = os.environ.get("TOUCH_SCHEDULE_HOST", "0.0.0.0")
    port = int(os.environ.get("TOUCH_SCHEDULE_PORT", "5055"))
    url = "http://127.0.0.1:" + str(port) + "/"
    if FROZEN:
        threading.Thread(target=open_kiosk_when_ready, args=(url,), daemon=True).start()
    app.run(host=host, port=port, debug=False, use_reloader=False)
