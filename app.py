"""
Jarvis Web — DeepSeek-style AI Chat Assistant
Flask backend with DeepSeek API (OpenAI-compatible), streaming, conversations, notes, tasks.
"""
import os
import json
import uuid
import datetime
import platform
import webbrowser
import threading
from flask import Flask, render_template, request, Response, jsonify, stream_with_context
from openai import OpenAI

# ═══════════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════════
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "YOUR_DEEPSEEK_API_KEY")
DEEPSEEK_BASE    = "https://api.deepseek.com"
DEEPSEEK_MODEL   = "deepseek-chat"

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
DATA_DIR    = os.path.join(BASE_DIR, "data")
CONVOS_DIR  = os.path.join(DATA_DIR, "conversations")
TASKS_FILE  = os.path.join(DATA_DIR, "tasks.json")
NOTES_FILE  = os.path.join(DATA_DIR, "notes.json")
MEMORY_FILE = os.path.join(DATA_DIR, "memory.json")

os.makedirs(CONVOS_DIR, exist_ok=True)

app = Flask(__name__, template_folder="templates", static_folder="static")

# DeepSeek client (OpenAI-compatible)
ds_client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE)

SYSTEM_PROMPT = (
    "You are Jarvis, a sophisticated AI assistant. "
    "You are helpful, concise, and friendly. "
    "When the user asks you to do something, do your best. "
    "Format your responses using Markdown when appropriate."
)

# ═══════════════════════════════════════════
# STORAGE HELPERS
# ═══════════════════════════════════════════
def load_json(path, default=None):
    if default is None:
        default = {}
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# ═══════════════════════════════════════════
# CONVERSATION MANAGEMENT
# ═══════════════════════════════════════════
def convo_path(convo_id):
    return os.path.join(CONVOS_DIR, f"{convo_id}.json")

def load_convo(convo_id):
    return load_json(convo_path(convo_id), {"id": convo_id, "title": "New Chat", "messages": []})

def save_convo(convo_id, data):
    save_json(convo_path(convo_id), data)

def list_convos():
    convos = []
    for f in os.listdir(CONVOS_DIR):
        if f.endswith(".json"):
            data = load_json(os.path.join(CONVOS_DIR, f))
            convos.append({
                "id": data.get("id", f.replace(".json", "")),
                "title": data.get("title", "Untitled"),
                "updated": data.get("updated", ""),
            })
    convos.sort(key=lambda c: c.get("updated", ""), reverse=True)
    return convos

def auto_title(messages):
    """Generate a short title from the first user message."""
    for m in messages:
        if m["role"] == "user":
            text = m["content"][:60].strip()
            if len(m["content"]) > 60:
                text += "..."
            return text
    return "New Chat"

# ═══════════════════════════════════════════
# ROUTES
# ═══════════════════════════════════════════
@app.route("/")
def index():
    return render_template("index.html")

# ── Conversations ──────────────────────────
@app.route("/api/conversations", methods=["GET"])
def api_list_convos():
    return jsonify(list_convos())

@app.route("/api/conversations", methods=["POST"])
def api_new_convo():
    cid = str(uuid.uuid4())[:8]
    data = {"id": cid, "title": "New Chat", "messages": [], "updated": datetime.datetime.now().isoformat()}
    save_convo(cid, data)
    return jsonify(data)

@app.route("/api/conversations/<cid>", methods=["GET"])
def api_get_convo(cid):
    return jsonify(load_convo(cid))

@app.route("/api/conversations/<cid>", methods=["DELETE"])
def api_delete_convo(cid):
    path = convo_path(cid)
    if os.path.exists(path):
        os.remove(path)
    return jsonify({"ok": True})

@app.route("/api/conversations/<cid>/rename", methods=["POST"])
def api_rename_convo(cid):
    data = load_convo(cid)
    data["title"] = request.json.get("title", data["title"])
    save_convo(cid, data)
    return jsonify({"ok": True})

# ── Chat / Streaming ──────────────────────
@app.route("/api/chat", methods=["POST"])
def api_chat():
    body = request.json
    cid = body.get("conversation_id")
    user_msg = body.get("message", "").strip()

    if not cid or not user_msg:
        return jsonify({"error": "Missing conversation_id or message"}), 400

    convo = load_convo(cid)
    convo["messages"].append({"role": "user", "content": user_msg})

    # Auto-title on first user message
    user_msgs = [m for m in convo["messages"] if m["role"] == "user"]
    if len(user_msgs) == 1:
        convo["title"] = auto_title(convo["messages"])

    convo["updated"] = datetime.datetime.now().isoformat()
    save_convo(cid, convo)

    # Build messages for DeepSeek
    api_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    # Send last 20 messages for context
    api_messages.extend(convo["messages"][-20:])

    def generate():
        full_response = ""
        try:
            stream = ds_client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=api_messages,
                stream=True,
                max_tokens=2048,
                temperature=0.7,
            )
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    token = chunk.choices[0].delta.content
                    full_response += token
                    yield f"data: {json.dumps({'token': token})}\n\n"
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            full_response = error_msg
            yield f"data: {json.dumps({'token': error_msg})}\n\n"

        # Save assistant response
        convo_fresh = load_convo(cid)
        convo_fresh["messages"].append({"role": "assistant", "content": full_response})
        convo_fresh["updated"] = datetime.datetime.now().isoformat()
        save_convo(cid, convo_fresh)

        yield f"data: {json.dumps({'done': True})}\n\n"

    return Response(stream_with_context(generate()), mimetype="text/event-stream")

# ── Tasks ──────────────────────────────────
@app.route("/api/tasks", methods=["GET"])
def api_get_tasks():
    data = load_json(TASKS_FILE, {"pending": []})
    return jsonify(data.get("pending", []))

@app.route("/api/tasks", methods=["POST"])
def api_add_task():
    task = request.json
    data = load_json(TASKS_FILE, {"pending": []})
    data["pending"].append({"task": task["task"], "time": task.get("time", "")})
    save_json(TASKS_FILE, data)
    return jsonify(data["pending"])

@app.route("/api/tasks/<int:idx>", methods=["DELETE"])
def api_delete_task(idx):
    data = load_json(TASKS_FILE, {"pending": []})
    if 0 <= idx < len(data["pending"]):
        data["pending"].pop(idx)
        save_json(TASKS_FILE, data)
    return jsonify(data["pending"])

# ── Notes ──────────────────────────────────
@app.route("/api/notes", methods=["GET"])
def api_get_notes():
    data = load_json(NOTES_FILE, {"items": []})
    return jsonify(data.get("items", []))

@app.route("/api/notes", methods=["POST"])
def api_add_note():
    note = request.json
    data = load_json(NOTES_FILE, {"items": []})
    data["items"].append({"text": note["text"], "time": datetime.datetime.now().strftime("%H:%M")})
    save_json(NOTES_FILE, data)
    return jsonify(data["items"])

@app.route("/api/notes/<int:idx>", methods=["DELETE"])
def api_delete_note(idx):
    data = load_json(NOTES_FILE, {"items": []})
    if 0 <= idx < len(data["items"]):
        data["items"].pop(idx)
        save_json(NOTES_FILE, data)
    return jsonify(data["items"])

# ── System Info ────────────────────────────
@app.route("/api/system-info", methods=["GET"])
def api_system_info():
    return jsonify({
        "os": f"{platform.system()} {platform.release()}",
        "machine": platform.machine(),
        "processor": platform.processor(),
        "python": platform.python_version(),
        "user": os.getlogin(),
    })

# ═══════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════
if __name__ == "__main__":
    print("\n  ⬡  Jarvis Web is starting...")
    print("  ➤  Open http://localhost:5000 in your browser\n")
    # Auto-open browser after a short delay
    threading.Timer(1.5, lambda: webbrowser.open("http://localhost:5000")).start()
    app.run(host="0.0.0.0", port=5000, debug=False)
