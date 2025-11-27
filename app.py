from flask import Flask, render_template, request, jsonify, send_from_directory, redirect, url_for
import json, os
from datetime import datetime
from pathlib import Path

app = Flask(__name__, static_folder="static", template_folder="templates")

DATA = "tasks.json"

def ensure_data_file():
    """Create empty tasks.json if missing."""
    if not os.path.exists(DATA):
        with open(DATA, "w", encoding="utf-8") as f:
            json.dump([], f, indent=4)

def load_tasks():
    ensure_data_file()
    try:
        with open(DATA, "r", encoding="utf-8") as f:
            tasks = json.load(f)
    except Exception:
        tasks = []

    # Normalize tasks to avoid missing keys in templates / client
    for i, t in enumerate(tasks):
        # make sure basic keys exist
        t.setdefault("title", f"Task {i+1}")
        t.setdefault("category", "General")
        t.setdefault("repeat", "None")
        t.setdefault("date", "")          # format YYYY-MM-DD or empty
        t.setdefault("notes", "")
        t.setdefault("done", False)
        t.setdefault("created", datetime.now().isoformat())
        t.setdefault("progress", 0)
        t.setdefault("id", i+1)
    return tasks

def save_tasks(tasks):
    # ensure ids are consistent integers
    for idx, t in enumerate(tasks, start=1):
        t["id"] = int(t.get("id", idx)) if t.get("id") is not None else idx
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=4, ensure_ascii=False)

@app.route("/")
def home():
    tasks = load_tasks()
    return render_template("index.html", tasks=tasks)

# API endpoints used by AJAX
@app.route("/tasks")
def tasks_api():
    return jsonify(load_tasks())

@app.route("/add", methods=["POST"])
def add_task():
    ensure_data_file()
    data = request.get_json() or request.form
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "missing title"}), 400

    category = data.get("category") or "General"
    repeat = data.get("repeat") or "None"
    date = data.get("date") or ""
    notes = data.get("notes") or ""
    created = datetime.now().isoformat()

    tasks = load_tasks()
    new_task = {
        "id": (max([t.get("id",0) for t in tasks]) + 1) if tasks else 1,
        "title": title,
        "category": category,
        "repeat": repeat,
        "date": date,
        "notes": notes,
        "done": False,
        "created": created,
        "progress": 0
    }
    tasks.append(new_task)
    save_tasks(tasks)
    return jsonify({"status":"ok", "task": new_task})

@app.route("/update/<int:index>", methods=["POST"])
def update(index):
    data = request.get_json() or request.form
    tasks = load_tasks()
    if index < 0 or index >= len(tasks):
        return jsonify({"error":"index out of range"}), 400

    # update fields safely
    tasks[index]["title"] = data.get("title", tasks[index].get("title"))
    tasks[index]["category"] = data.get("category", tasks[index].get("category"))
    tasks[index]["repeat"] = data.get("repeat", tasks[index].get("repeat"))
    tasks[index]["date"] = data.get("date", tasks[index].get("date"))
    tasks[index]["notes"] = data.get("notes", tasks[index].get("notes"))
    # optionally progress/done can be updated too
    if "done" in data:
        tasks[index]["done"] = bool(data.get("done"))
    if "progress" in data:
        try:
            tasks[index]["progress"] = int(data.get("progress"))
        except:
            pass

    save_tasks(tasks)
    return jsonify({"status":"ok", "task": tasks[index]})

@app.route("/toggle/<int:index>", methods=["POST"])
def toggle(index):
    tasks = load_tasks()
    if index < 0 or index >= len(tasks):
        return jsonify({"error":"index out of range"}), 400
    tasks[index]["done"] = not bool(tasks[index].get("done", False))
    # update progress quick heuristic
    tasks[index]["progress"] = 100 if tasks[index]["done"] else 0
    save_tasks(tasks)
    return jsonify({"status":"ok", "done": tasks[index]["done"]})

@app.route("/delete/<int:index>", methods=["POST"])
def delete(index):
    tasks = load_tasks()
    if index < 0 or index >= len(tasks):
        return jsonify({"error":"index out of range"}), 400
    removed = tasks.pop(index)
    save_tasks(tasks)
    return jsonify({"status":"ok", "removed": removed.get("id")})

# serve favicon or other static files if needed
@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(app.static_folder, filename)

# favicon handler
@app.route("/favicon.ico")
def favicon():
    return redirect(url_for('static', filename='favicon.svg'))

if __name__ == "__main__":
    # ensure file exists before starting
    ensure_data_file()
    app.run(debug=True)
