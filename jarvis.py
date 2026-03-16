"""
Jarvis — Premium AI Assistant
Enhanced with chat bubbles, animations, sidebar panels,
command history, notes, system info, timer, and more.
"""
import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
import json
import os
import sys
import webbrowser
import datetime
import subprocess
import platform
import urllib.request
from huggingface_hub import InferenceClient

# ═══════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════
HF_TOKEN = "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"
AI_MODEL = "mistralai/Mistral-7B-Instruct-v0.1"

# Color palette
C = {
    "bg":        "#0a0a0f",
    "bg2":       "#10101a",
    "panel":     "#12121e",
    "card":      "#181828",
    "card_hi":   "#1e1e32",
    "input_bg":  "#14142a",
    "divider":   "#2a2a3a",
    "accent":    "#6c63ff",     # purple accent
    "accent_hi": "#7f78ff",
    "green":     "#00e676",
    "cyan":      "#00e5ff",
    "red":       "#ff5252",
    "orange":    "#ffab40",
    "white":     "#e8e8f0",
    "muted":     "#5a5a7a",
    "time":      "#3a3a56",
    "user_bg":   "#1a2840",    # chat bubble bg for user
    "bot_bg":    "#181830",    # chat bubble bg for bot
}

FONT       = ("Segoe UI", 11)
FONT_BOLD  = ("Segoe UI", 11, "bold")
FONT_MONO  = ("Consolas", 11)
FONT_SM    = ("Segoe UI", 9)
FONT_SM_B  = ("Segoe UI", 9, "bold")
FONT_XS    = ("Segoe UI", 8)
FONT_TITLE = ("Segoe UI", 14, "bold")
FONT_HEAD  = ("Segoe UI", 10, "bold")

# ═══════════════════════════════════════════
# AI ENGINE
# ═══════════════════════════════════════════
client = InferenceClient(token=HF_TOKEN)
conversation_history = []

def ask_ai(question):
    conversation_history.append(f"User: {question}")
    context = "\n".join(conversation_history[-10:])
    prompt = f"{context}\nJarvis:"
    try:
        response = client.text_generation(
            model=AI_MODEL,
            prompt=prompt,
            max_new_tokens=200,
            stop=["User:"],
        )
        answer = response.strip()
        conversation_history.append(f"Jarvis: {answer}")
        return answer
    except Exception as e:
        return f"AI error: {str(e)}"

# ═══════════════════════════════════════════
# PERSISTENT STORAGE
# ═══════════════════════════════════════════
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
MEMORY_FILE = os.path.join(BASE_DIR, "memory.json")
TASKS_FILE  = os.path.join(BASE_DIR, "tasks.json")
NOTES_FILE  = os.path.join(BASE_DIR, "notes.json")

def load_json(path):
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return {}

def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

memory = load_json(MEMORY_FILE)
tasks  = load_json(TASKS_FILE)
notes  = load_json(NOTES_FILE)
if "items" not in notes:
    notes["items"] = []

# ═══════════════════════════════════════════
# TIMER STATE
# ═══════════════════════════════════════════
timer_state = {"running": False, "seconds": 0, "after_id": None}

def start_timer():
    timer_state["running"] = True
    timer_state["seconds"] = 0
    _tick_timer()
    append_chat("Jarvis", "Timer started.", "bot")

def stop_timer():
    timer_state["running"] = False
    if timer_state["after_id"]:
        root.after_cancel(timer_state["after_id"])
        timer_state["after_id"] = None
    s = timer_state["seconds"]
    m, s2 = divmod(s, 60)
    h, m2 = divmod(m, 60)
    append_chat("Jarvis", f"Timer stopped at {h:02d}:{m2:02d}:{s2:02d}", "bot")

def _tick_timer():
    if not timer_state["running"]:
        return
    timer_state["seconds"] += 1
    s = timer_state["seconds"]
    m, s2 = divmod(s, 60)
    h, m2 = divmod(m, 60)
    status_var.set(f"  Timer: {h:02d}:{m2:02d}:{s2:02d}")
    timer_state["after_id"] = root.after(1000, _tick_timer)

# ═══════════════════════════════════════════
# CHAT DISPLAY
# ═══════════════════════════════════════════
last_jarvis_response = ""
command_history = []
history_index = [-1]  # mutable ref

def timestamp():
    return datetime.datetime.now().strftime("%H:%M")

def append_chat(who, text, tag):
    """Thread-safe chat insertion with styled bubbles."""
    def _insert():
        global last_jarvis_response
        chat_box.config(state=tk.NORMAL)
        ts = timestamp()

        # Insert spacing
        chat_box.insert(tk.END, "\n")

        # Timestamp
        chat_box.insert(tk.END, f"  {ts}  ", "ts")

        # Speaker
        chat_box.insert(tk.END, f"{who}\n", f"{tag}_name")

        # Message body inside styled block
        chat_box.insert(tk.END, f"  {text}\n", f"{tag}_body")

        chat_box.see(tk.END)
        chat_box.config(state=tk.DISABLED)
        if who == "Jarvis":
            last_jarvis_response = text
    root.after(0, _insert)

def show_thinking(on=True):
    def _do():
        if on:
            thinking_dot.config(fg=C["accent"])
            status_var.set("  Jarvis is thinking...")
        else:
            thinking_dot.config(fg=C["bg"])
            if not timer_state["running"]:
                status_var.set("")
    root.after(0, _do)

# ═══════════════════════════════════════════
# COMMAND PROCESSING
# ═══════════════════════════════════════════
SAFE_CALC = set("0123456789+-*/.() %")

# Help text dictionary
COMMANDS = {
    "remember my name [name]":  "Save your name",
    "what is my name":          "Recall your name",
    "what time is it":          "Show current time",
    "what date is it":          "Show today's date",
    "calc [expression]":        "Calculate math expression",
    "search [query]":           "Google search",
    "open youtube / github":    "Open website",
    "open notepad / explorer":  "Open Windows app",
    "remind me to [X] at [HH:MM]": "Set a reminder",
    "note [text]":              "Save a note",
    "show notes":               "List all saved notes",
    "delete note [#]":          "Delete a note by number",
    "system info":              "Show PC info",
    "timer start / stop":       "Start or stop a timer",
    "weather [city]":           "Get weather (text)",
    "clear":                    "Clear chat",
    "help":                     "Show this list",
}

def run_command(command):
    command = command.strip()
    if not command:
        return

    # Save to history
    command_history.append(command)
    history_index[0] = len(command_history)

    append_chat("You", command, "user")

    def process():
        cmd = command.lower()

        # ── Memory ──────────────
        if "remember my name" in cmd:
            name = command.split("remember my name", 1)[-1].strip()
            if not name:
                name = command.split("Remember my name", 1)[-1].strip()
            memory["name"] = name
            save_json(MEMORY_FILE, memory)
            append_chat("Jarvis", f"Got it! I'll remember your name is {name}.", "bot")

        elif cmd in ("what is my name", "what's my name", "whats my name"):
            if "name" in memory:
                append_chat("Jarvis", f"Your name is {memory['name']}.", "bot")
            else:
                append_chat("Jarvis", "I don't know your name yet. Say 'remember my name [name]'.", "bot")

        # ── Time / Date ─────────
        elif any(k in cmd for k in ("what time", "current time", "the time")):
            now = datetime.datetime.now().strftime("%I:%M:%S %p")
            append_chat("Jarvis", f"The time is {now}", "bot")

        elif any(k in cmd for k in ("what date", "today's date", "what day", "the date")):
            today = datetime.datetime.now().strftime("%A, %d %B %Y")
            append_chat("Jarvis", f"Today is {today}", "bot")

        # ── Calculator ──────────
        elif cmd.startswith("calc") or cmd.startswith("calculate"):
            expr = command.split(" ", 1)[1].strip() if " " in command else ""
            if expr and all(c in SAFE_CALC for c in expr):
                try:
                    result = eval(expr)
                    append_chat("Jarvis", f"{expr} = {result}", "bot")
                except Exception:
                    append_chat("Jarvis", "Invalid expression. Try: calc 2*(3+4)", "bot")
            else:
                append_chat("Jarvis", "Usage: calc [expression]  e.g. calc 12 * 8", "bot")

        # ── Web ─────────────────
        elif "open youtube" in cmd:
            append_chat("Jarvis", "Opening YouTube...", "bot")
            webbrowser.open("https://youtube.com")

        elif "open github" in cmd:
            append_chat("Jarvis", "Opening GitHub...", "bot")
            webbrowser.open("https://github.com")

        elif cmd.startswith("search"):
            query = command[6:].strip()
            if query:
                append_chat("Jarvis", f"Searching: {query}", "bot")
                webbrowser.open(f"https://www.google.com/search?q={query.replace(' ', '+')}")
            else:
                append_chat("Jarvis", "What should I search for?", "bot")

        # ── Apps ────────────────
        elif "open notepad" in cmd:
            append_chat("Jarvis", "Opening Notepad...", "bot")
            subprocess.Popen("notepad.exe")

        elif "open explorer" in cmd or "open file explorer" in cmd:
            append_chat("Jarvis", "Opening File Explorer...", "bot")
            subprocess.Popen("explorer.exe")

        # ── Reminders ───────────
        elif "remind me to" in cmd:
            try:
                parts = command.lower().replace("remind me to", "").split(" at ")
                task_text = parts[0].strip()
                task_time = parts[1].strip()
                if "pending" not in tasks:
                    tasks["pending"] = []
                tasks["pending"].append({"task": task_text, "time": task_time})
                save_json(TASKS_FILE, tasks)
                root.after(0, refresh_tasks)
                append_chat("Jarvis", f"Reminder set: '{task_text}' at {task_time}", "bot")
            except Exception:
                append_chat("Jarvis", "Format: remind me to [task] at [HH:MM]", "bot")

        # ── Notes ───────────────
        elif cmd.startswith("note "):
            text = command[5:].strip()
            if text:
                notes["items"].append({"text": text, "time": timestamp()})
                save_json(NOTES_FILE, notes)
                root.after(0, refresh_notes)
                append_chat("Jarvis", f"Note saved.", "bot")

        elif cmd == "show notes":
            if not notes["items"]:
                append_chat("Jarvis", "No notes saved yet.", "bot")
            else:
                lines = [f"  {i+1}. {n['text']}  ({n['time']})" for i, n in enumerate(notes["items"])]
                append_chat("Jarvis", "Your notes:\n" + "\n".join(lines), "bot")

        elif cmd.startswith("delete note"):
            try:
                idx = int(command.split()[-1]) - 1
                removed = notes["items"].pop(idx)
                save_json(NOTES_FILE, notes)
                root.after(0, refresh_notes)
                append_chat("Jarvis", f"Deleted note: '{removed['text']}'", "bot")
            except Exception:
                append_chat("Jarvis", "Usage: delete note [number]", "bot")

        # ── System Info ─────────
        elif cmd in ("system info", "sysinfo", "system"):
            info = (
                f"OS: {platform.system()} {platform.release()} ({platform.version()})\n"
                f"  Machine: {platform.machine()}\n"
                f"  Processor: {platform.processor()}\n"
                f"  Python: {platform.python_version()}\n"
                f"  User: {os.getlogin()}"
            )
            append_chat("Jarvis", info, "bot")

        # ── Timer ───────────────
        elif cmd in ("timer start", "start timer"):
            root.after(0, start_timer)

        elif cmd in ("timer stop", "stop timer"):
            root.after(0, stop_timer)

        # ── Weather ─────────────
        elif cmd.startswith("weather"):
            city = command[7:].strip()
            if not city:
                city = "Colombo"
            try:
                url = f"https://wttr.in/{city}?format=3"
                req = urllib.request.urlopen(url, timeout=5)
                result = req.read().decode().strip()
                append_chat("Jarvis", result, "bot")
            except Exception:
                append_chat("Jarvis", "Couldn't fetch weather. Check the city name.", "bot")

        # ── Utils ───────────────
        elif cmd in ("clear", "clear chat", "cls"):
            root.after(0, clear_chat)

        elif cmd == "help":
            lines = []
            for k, v in COMMANDS.items():
                lines.append(f"  {k:33s} {v}")
            append_chat("Jarvis", "Available commands:\n" + "\n".join(lines), "bot")

        # ── AI Fallback ─────────
        else:
            show_thinking(True)
            answer = ask_ai(command)
            show_thinking(False)
            append_chat("Jarvis", answer, "bot")

    threading.Thread(target=process, daemon=True).start()

# ═══════════════════════════════════════════
# SIDEBAR REFRESH
# ═══════════════════════════════════════════
def refresh_tasks():
    for w in task_inner.winfo_children():
        w.destroy()
    pending = tasks.get("pending", [])
    if not pending:
        tk.Label(task_inner, text="No reminders yet", bg=C["card"],
                 fg=C["muted"], font=FONT_XS).pack(pady=6)
        return
    for i, t in enumerate(pending):
        row = tk.Frame(task_inner, bg=C["card"])
        row.pack(fill=tk.X, padx=6, pady=2)
        tk.Label(row, text=t["time"], bg=C["card"], fg=C["accent"],
                 font=FONT_XS, width=6, anchor="w").pack(side=tk.LEFT)
        tk.Label(row, text=t["task"], bg=C["card"], fg=C["white"],
                 font=FONT_XS, anchor="w", wraplength=120).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
        idx = i
        done_btn = tk.Button(row, text="✓", bg=C["card"], fg=C["green"], relief=tk.FLAT,
                  font=FONT_XS, cursor="hand2", command=lambda j=idx: complete_task(j))
        done_btn.pack(side=tk.RIGHT, padx=1)
        del_btn = tk.Button(row, text="✕", bg=C["card"], fg=C["red"], relief=tk.FLAT,
                  font=FONT_XS, cursor="hand2", command=lambda j=idx: delete_task(j))
        del_btn.pack(side=tk.RIGHT, padx=1)

def complete_task(i):
    t = tasks["pending"].pop(i)
    save_json(TASKS_FILE, tasks)
    refresh_tasks()
    append_chat("Jarvis", f"Completed: '{t['task']}'", "bot")

def delete_task(i):
    tasks["pending"].pop(i)
    save_json(TASKS_FILE, tasks)
    refresh_tasks()

def refresh_notes():
    for w in notes_inner.winfo_children():
        w.destroy()
    if not notes["items"]:
        tk.Label(notes_inner, text="No notes yet", bg=C["card"],
                 fg=C["muted"], font=FONT_XS).pack(pady=6)
        return
    for i, n in enumerate(notes["items"]):
        row = tk.Frame(notes_inner, bg=C["card"])
        row.pack(fill=tk.X, padx=6, pady=1)
        tk.Label(row, text=f"{i+1}.", bg=C["card"], fg=C["muted"],
                 font=FONT_XS, width=3, anchor="w").pack(side=tk.LEFT)
        tk.Label(row, text=n["text"], bg=C["card"], fg=C["white"],
                 font=FONT_XS, anchor="w", wraplength=140).pack(side=tk.LEFT, fill=tk.X, expand=True)
        del_btn = tk.Button(row, text="✕", bg=C["card"], fg=C["red"], relief=tk.FLAT,
                  font=FONT_XS, cursor="hand2",
                  command=lambda j=i: (notes["items"].pop(j), save_json(NOTES_FILE, notes), refresh_notes()))
        del_btn.pack(side=tk.RIGHT, padx=1)

# ═══════════════════════════════════════════
# UTILITIES
# ═══════════════════════════════════════════
def clear_chat():
    chat_box.config(state=tk.NORMAL)
    chat_box.delete(1.0, tk.END)
    chat_box.config(state=tk.DISABLED)
    conversation_history.clear()
    append_chat("Jarvis", "Chat cleared. Fresh start!", "bot")

def copy_last():
    if last_jarvis_response:
        root.clipboard_clear()
        root.clipboard_append(last_jarvis_response)
        status_var.set("  Copied to clipboard!")
        root.after(2500, lambda: status_var.set(""))

def send_command(event=None):
    cmd = command_entry.get().strip()
    command_entry.delete(0, tk.END)
    if cmd:
        run_command(cmd)

def on_history_up(event):
    if command_history and history_index[0] > 0:
        history_index[0] -= 1
        command_entry.delete(0, tk.END)
        command_entry.insert(0, command_history[history_index[0]])

def on_history_down(event):
    if history_index[0] < len(command_history) - 1:
        history_index[0] += 1
        command_entry.delete(0, tk.END)
        command_entry.insert(0, command_history[history_index[0]])
    else:
        history_index[0] = len(command_history)
        command_entry.delete(0, tk.END)

def toggle_on_top():
    current = root.attributes("-topmost")
    root.attributes("-topmost", not current)
    pin_btn.config(fg=C["accent"] if not current else C["muted"])

def hover_btn(btn, enter=True, fg_on=None, fg_off=None):
    btn.config(fg=fg_on if enter else fg_off)

# ═══════════════════════════════════════════
# GUI BUILD
# ═══════════════════════════════════════════
root = tk.Tk()
root.title("Jarvis — AI Assistant")
root.geometry("1020x660")
root.minsize(800, 500)
root.configure(bg=C["bg"])

# ── HEADER ──────────────────────────────────
header = tk.Frame(root, bg=C["panel"], height=48)
header.pack(fill=tk.X, side=tk.TOP)
header.pack_propagate(False)

# Left: logo + title
logo_frame = tk.Frame(header, bg=C["panel"])
logo_frame.pack(side=tk.LEFT, padx=14)

thinking_dot = tk.Label(logo_frame, text="●", bg=C["panel"], fg=C["bg"],
                        font=("Segoe UI", 14))
thinking_dot.pack(side=tk.LEFT, padx=(0, 6))

tk.Label(logo_frame, text="JARVIS", bg=C["panel"], fg=C["white"],
         font=FONT_TITLE).pack(side=tk.LEFT)
tk.Label(logo_frame, text="v2.0", bg=C["panel"], fg=C["muted"],
         font=FONT_XS).pack(side=tk.LEFT, padx=6, pady=(4, 0))

# Right: toolbar buttons
def make_tool_btn(parent, text, cmd, fg=None):
    fg = fg or C["muted"]
    b = tk.Button(parent, text=text, command=cmd, bg=C["panel"],
                  fg=fg, relief=tk.FLAT, font=FONT_SM, cursor="hand2", padx=8)
    b.pack(side=tk.RIGHT, padx=3, pady=8)
    b.bind("<Enter>", lambda e: hover_btn(b, True, C["white"], fg))
    b.bind("<Leave>", lambda e: hover_btn(b, False, fg, fg))
    return b

pin_btn = make_tool_btn(header, "Pin", toggle_on_top)
make_tool_btn(header, "Copy Last", copy_last)
make_tool_btn(header, "Clear", lambda: clear_chat())
make_tool_btn(header, "Help", lambda: run_command("help"))

# ── STATUS BAR ──────────────────────────────
status_var = tk.StringVar()
status_bar = tk.Frame(root, bg=C["bg2"], height=22)
status_bar.pack(fill=tk.X, side=tk.BOTTOM)
status_bar.pack_propagate(False)
tk.Label(status_bar, textvariable=status_var, bg=C["bg2"], fg=C["muted"],
         font=FONT_XS, anchor="w").pack(side=tk.LEFT, padx=10)

# ── BOTTOM INPUT BAR ───────────────────────
input_bar = tk.Frame(root, bg=C["panel"], height=54)
input_bar.pack(fill=tk.X, side=tk.BOTTOM)
input_bar.pack_propagate(False)

command_entry = tk.Entry(input_bar, font=FONT_MONO, bg=C["input_bg"],
                         fg=C["white"], insertbackground=C["accent"],
                         relief=tk.FLAT, bd=8,
                         selectbackground=C["accent"], selectforeground=C["white"])
command_entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(12, 4), pady=8)
command_entry.bind("<Return>", send_command)
command_entry.bind("<Up>", on_history_up)
command_entry.bind("<Down>", on_history_down)

def make_action_btn(parent, text, cmd, bg_color=None):
    bg_color = bg_color or C["accent"]
    b = tk.Button(parent, text=text, command=cmd, bg=bg_color, fg=C["white"],
                  relief=tk.FLAT, font=FONT_SM_B, cursor="hand2", padx=12)
    b.pack(side=tk.LEFT, padx=3, pady=8)
    b.bind("<Enter>", lambda e: b.config(bg=C["accent_hi"]))
    b.bind("<Leave>", lambda e: b.config(bg=bg_color))
    return b

make_action_btn(input_bar, "Send  ➤", send_command)
make_action_btn(input_bar, "YouTube", lambda: run_command("open youtube"), C["card_hi"])
make_action_btn(input_bar, "Search", lambda: run_command(f"search {command_entry.get()}"), C["card_hi"])

# ── MAIN CONTENT ────────────────────────────
content = tk.Frame(root, bg=C["bg"])
content.pack(fill=tk.BOTH, expand=True)

# ── SIDEBAR ─────────────────────────────────
sidebar = tk.Frame(content, bg=C["card"], width=220)
sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=(8, 0), pady=8)
sidebar.pack_propagate(False)

def section_header(parent, text):
    f = tk.Frame(parent, bg=C["card"])
    f.pack(fill=tk.X, padx=10, pady=(10, 2))
    tk.Label(f, text=text, bg=C["card"], fg=C["accent"],
             font=FONT_SM_B).pack(side=tk.LEFT)
    sep = tk.Frame(parent, bg=C["divider"], height=1)
    sep.pack(fill=tk.X, padx=10, pady=(0, 4))

# -- Tasks Section --
section_header(sidebar, "REMINDERS")
task_inner = tk.Frame(sidebar, bg=C["card"])
task_inner.pack(fill=tk.X)

# -- Notes Section --
section_header(sidebar, "NOTES")
notes_inner = tk.Frame(sidebar, bg=C["card"])
notes_inner.pack(fill=tk.X)

# -- Quick Commands Section --
section_header(sidebar, "QUICK")
quick_inner = tk.Frame(sidebar, bg=C["card"])
quick_inner.pack(fill=tk.X, padx=6, pady=2)

quick_cmds = [
    ("📅 Date",     "what date is it"),
    ("🕐 Time",     "what time is it"),
    ("🧮 Calc",     "calc "),
    ("📁 Files",    "open explorer"),
    ("📝 Notepad",  "open notepad"),
    ("🌤 Weather",  "weather "),
    ("⏱ Timer",     "timer start"),
    ("💻 SysInfo",  "system info"),
]

for label, cmd in quick_cmds:
    b = tk.Button(quick_inner, text=label, anchor="w",
                  command=lambda c=cmd: (
                      command_entry.delete(0, tk.END),
                      command_entry.insert(0, c),
                      (run_command(c) if not c.endswith(" ") else command_entry.focus())
                  ),
                  bg=C["card"], fg=C["muted"], relief=tk.FLAT,
                  font=FONT_XS, cursor="hand2", padx=6, pady=2)
    b.pack(fill=tk.X, pady=1)
    b.bind("<Enter>", lambda e, btn=b: btn.config(fg=C["white"], bg=C["card_hi"]))
    b.bind("<Leave>", lambda e, btn=b: btn.config(fg=C["muted"], bg=C["card"]))

# ── CHAT AREA ───────────────────────────────
chat_frame = tk.Frame(content, bg=C["bg"])
chat_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=8, pady=8)

chat_box = tk.Text(
    chat_frame, bg=C["panel"], fg=C["white"], font=FONT,
    relief=tk.FLAT, bd=0, wrap=tk.WORD, spacing1=2, spacing3=2,
    state=tk.DISABLED, padx=14, pady=10,
    highlightthickness=0
)
chat_box.pack(fill=tk.BOTH, expand=True)

# Scrollbar
scrollbar = tk.Scrollbar(chat_box, command=chat_box.yview, bg=C["panel"],
                          troughcolor=C["panel"], width=10,
                          relief=tk.FLAT, bd=0)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
chat_box.config(yscrollcommand=scrollbar.set)

# Chat text tags
chat_box.tag_config("ts",        foreground=C["time"],   font=FONT_XS)
chat_box.tag_config("user_name", foreground=C["cyan"],   font=FONT_BOLD)
chat_box.tag_config("user_body", foreground=C["white"],  font=FONT,
                    lmargin1=20, lmargin2=20, spacing3=6,
                    background=C["user_bg"], relief=tk.FLAT)
chat_box.tag_config("bot_name",  foreground=C["green"],  font=FONT_BOLD)
chat_box.tag_config("bot_body",  foreground=C["white"],  font=FONT,
                    lmargin1=20, lmargin2=20, spacing3=6,
                    background=C["bot_bg"], relief=tk.FLAT)

# ═══════════════════════════════════════════
# START
# ═══════════════════════════════════════════
refresh_tasks()
refresh_notes()
append_chat("Jarvis", "Online and ready. Type 'help' to see available commands.", "bot")
command_entry.focus()
root.mainloop()