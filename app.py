from flask import Flask, render_template, request, jsonify
from datetime import date, datetime
import sqlite3
from pathlib import Path

app = Flask(__name__)
DB = Path(__file__).with_name("gym.db")

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.executescript("""
        PRAGMA foreign_keys = ON;
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, phone TEXT, email TEXT,
            joined_on TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Active'
        );
        CREATE TABLE IF NOT EXISTS trainers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, phone TEXT, specialization TEXT
        );
        CREATE TABLE IF NOT EXISTS plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, duration_months INTEGER NOT NULL,
            fee REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS memberships (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL, plan_id INTEGER NOT NULL,
            start_date TEXT NOT NULL, end_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Active',
            FOREIGN KEY(member_id) REFERENCES members(id),
            FOREIGN KEY(plan_id) REFERENCES plans(id)
        );
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL, amount REAL NOT NULL,
            paid_on TEXT NOT NULL, method TEXT DEFAULT 'Cash',
            note TEXT,
            FOREIGN KEY(member_id) REFERENCES members(id)
        );
        CREATE TABLE IF NOT EXISTS workouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL, title TEXT NOT NULL,
            exercise TEXT NOT NULL, sets_count INTEGER DEFAULT 3,
            reps TEXT DEFAULT '10', scheduled_day TEXT,
            FOREIGN KEY(member_id) REFERENCES members(id)
        );
        CREATE TABLE IF NOT EXISTS progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL, recorded_on TEXT NOT NULL,
            weight REAL, height REAL, notes TEXT,
            FOREIGN KEY(member_id) REFERENCES members(id)
        );
        """)
        if con.execute("SELECT COUNT(*) FROM plans").fetchone()[0] == 0:
            con.executemany("INSERT INTO plans(name,duration_months,fee) VALUES(?,?,?)",
                [("Monthly",1,1000),("Quarterly",3,2700),("Half-Yearly",6,5000),("Yearly",12,9000)])

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/api/dashboard")
def dashboard():
    with connect() as con:
        members = con.execute("SELECT COUNT(*) FROM members").fetchone()[0]
        trainers = con.execute("SELECT COUNT(*) FROM trainers").fetchone()[0]
        revenue = con.execute("SELECT COALESCE(SUM(amount),0) FROM payments").fetchone()[0]
        active = con.execute("SELECT COUNT(*) FROM memberships WHERE status='Active' AND end_date>=?", (date.today().isoformat(),)).fetchone()[0]
        recent = con.execute("""SELECT p.id,m.name,p.amount,p.paid_on,p.method
            FROM payments p JOIN members m ON m.id=p.member_id
            ORDER BY p.id DESC LIMIT 5""").fetchall()
    return jsonify({"members":members,"trainers":trainers,"revenue":revenue,
                    "active_memberships":active,"recent":[dict(x) for x in recent]})

@app.get("/api/<kind>")
def list_items(kind):
    tables = {"members":"members","trainers":"trainers","plans":"plans",
              "payments":"payments","workouts":"workouts","progress":"progress",
              "memberships":"memberships"}
    if kind not in tables: return jsonify(error="Unknown resource"),404
    with connect() as con:
        rows = con.execute(f"SELECT * FROM {tables[kind]} ORDER BY id DESC").fetchall()
    return jsonify([dict(x) for x in rows])

@app.post("/api/<kind>")
def create_item(kind):
    data = request.get_json(silent=True) or {}
    allowed = {
      "members": (["name","phone","email","joined_on","status"], ["name"]),
      "trainers": (["name","phone","specialization"], ["name"]),
      "plans": (["name","duration_months","fee"], ["name","duration_months","fee"]),
      "payments": (["member_id","amount","paid_on","method","note"], ["member_id","amount","paid_on"]),
      "workouts": (["member_id","title","exercise","sets_count","reps","scheduled_day"], ["member_id","title","exercise"]),
      "progress": (["member_id","recorded_on","weight","height","notes"], ["member_id","recorded_on"]),
      "memberships": (["member_id","plan_id","start_date","end_date","status"], ["member_id","plan_id","start_date","end_date"])
    }
    if kind not in allowed: return jsonify(error="Unknown resource"),404
    fields, required = allowed[kind]
    missing = [x for x in required if data.get(x) in (None,"")]
    if missing: return jsonify(error="Required: " + ", ".join(missing)),400
    values = {k:data.get(k) for k in fields if k in data}
    if kind=="members" and not values.get("joined_on"): values["joined_on"]=date.today().isoformat()
    if kind=="members" and not values.get("status"): values["status"]="Active"
    if kind=="payments" and not values.get("method"): values["method"]="Cash"
    if kind=="workouts":
        values.setdefault("sets_count",3); values.setdefault("reps","10")
    if kind=="memberships": values.setdefault("status","Active")
    cols = list(values.keys())
    sql = f"INSERT INTO {kind} ({','.join(cols)}) VALUES ({','.join(['?']*len(cols))})"
    try:
        with connect() as con:
            cur = con.execute(sql, [values[c] for c in cols])
            new_id = cur.lastrowid
        return jsonify(id=new_id,message="Created"),201
    except sqlite3.IntegrityError as e:
        return jsonify(error="Related member or plan does not exist. Check IDs."),400

@app.delete("/api/<kind>/<int:item_id>")
def delete_item(kind,item_id):
    if kind not in {"members","trainers","plans","payments","workouts","progress","memberships"}:
        return jsonify(error="Unknown resource"),404
    try:
        with connect() as con:
            cur=con.execute(f"DELETE FROM {kind} WHERE id=?",(item_id,))
            if cur.rowcount==0: return jsonify(error="Not found"),404
        return jsonify(message="Deleted")
    except sqlite3.IntegrityError:
        return jsonify(error="This record is linked to other records and cannot be deleted."),400

@app.get("/api/member-options")
def member_options():
    with connect() as con:
        rows=con.execute("SELECT id,name FROM members ORDER BY name").fetchall()
    return jsonify([dict(x) for x in rows])

@app.get("/api/plan-options")
def plan_options():
    with connect() as con:
        rows=con.execute("SELECT id,name,fee,duration_months FROM plans ORDER BY duration_months").fetchall()
    return jsonify([dict(x) for x in rows])

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
