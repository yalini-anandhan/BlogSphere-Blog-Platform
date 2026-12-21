import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from database import init_db, get_db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-this-secret")
init_db()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.get("/")
def index():
    return redirect(url_for("dashboard" if session.get("user_id") else "login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or len(name) > 80 or "@" not in email or len(password) < 8:
            flash("Enter a name, valid email and password of at least 8 characters.", "error")
            return render_template("register.html")
        db = get_db()
        try:
            cur = db.execute("INSERT INTO users (name,email,password_hash) VALUES (?,?,?)",
                             (name, email, generate_password_hash(password)))
            db.commit()
            session.clear()
            session["user_id"] = cur.lastrowid
            session["user_name"] = name
            return redirect(url_for("dashboard"))
        except Exception:
            db.rollback()
            flash("That email may already be registered. Try logging in.", "error")
        finally:
            db.close()
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        db.close()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("dashboard"))
        flash("Email or password is incorrect.", "error")
    return render_template("login.html")

@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.get("/dashboard")
@login_required
def dashboard():
    db = get_db()
    tasks = db.execute("""SELECT * FROM tasks WHERE user_id=?
        ORDER BY CASE status WHEN 'pending' THEN 0 ELSE 1 END,
        CASE priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END, due_date""",
        (session["user_id"],)).fetchall()
    db.close()
    return render_template("dashboard.html", tasks=tasks)

@app.post("/tasks")
@login_required
def create_task():
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()[:1000]
    priority = request.form.get("priority", "medium")
    due_date = request.form.get("due_date") or None
    if not title or len(title) > 120 or priority not in {"low","medium","high"}:
        flash("Enter a valid task title and priority.", "error")
        return redirect(url_for("dashboard"))
    db = get_db()
    db.execute("INSERT INTO tasks(user_id,title,description,priority,due_date) VALUES(?,?,?,?,?)",
               (session["user_id"], title, description, priority, due_date))
    db.commit()
    db.close()
    flash("Task added.", "success")
    return redirect(url_for("dashboard"))

@app.post("/tasks/<int:task_id>/toggle")
@login_required
def toggle_task(task_id):
    db = get_db()
    task = db.execute("SELECT status FROM tasks WHERE id=? AND user_id=?",
                      (task_id, session["user_id"])).fetchone()
    if task:
        status = "completed" if task["status"] == "pending" else "pending"
        db.execute("UPDATE tasks SET status=? WHERE id=? AND user_id=?",
                   (status, task_id, session["user_id"]))
        db.commit()
    db.close()
    return redirect(url_for("dashboard"))

@app.route("/tasks/<int:task_id>/edit", methods=["GET","POST"])
@login_required
def edit_task(task_id):
    db = get_db()
    task = db.execute("SELECT * FROM tasks WHERE id=? AND user_id=?",
                      (task_id, session["user_id"])).fetchone()
    if not task:
        db.close()
        flash("Task not found.", "error")
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()[:1000]
        priority = request.form.get("priority", "medium")
        due_date = request.form.get("due_date") or None
        if not title or len(title) > 120 or priority not in {"low","medium","high"}:
            flash("Enter a valid title and priority.", "error")
        else:
            db.execute("""UPDATE tasks SET title=?,description=?,priority=?,due_date=?
                          WHERE id=? AND user_id=?""",
                       (title, description, priority, due_date, task_id, session["user_id"]))
            db.commit()
            db.close()
            flash("Task updated.", "success")
            return redirect(url_for("dashboard"))
    db.close()
    return render_template("edit_task.html", task=task)

@app.post("/tasks/<int:task_id>/delete")
@login_required
def delete_task(task_id):
    db = get_db()
    db.execute("DELETE FROM tasks WHERE id=? AND user_id=?", (task_id, session["user_id"]))
    db.commit()
    db.close()
    flash("Task deleted.", "success")
    return redirect(url_for("dashboard"))

@app.get("/health")
def health():
    return jsonify(status="ok")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
