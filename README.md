# JARVIS — Premium AI Assistant

JARVIS is a sophisticated, multi-platform AI assistant designed to enhance your productivity with a sleek, modern interface. It comes in both a feature-rich Desktop version (built with Tkinter) and a streaming Web version (built with Flask).

## 🚀 Features

### 💻 Desktop Version (`jarvis.py`)
- **AI Chat**: Powered by Mistral-7B via Hugging Face.
- **Reminders**: Set time-based tasks and get notified.
- **Notes**: Save and manage quick notes directly in the sidebar.
- **System Info**: Quick access to your PC specifications and OS details.
- **Utilities**: Built-in calculator, weather forecasts, and timer.
- **App Control**: Quickly open YouTube, GitHub, Notepad, or File Explorer via voice/text commands.
- **Modern UI**: Dark mode with accent colors, chat bubbles, and micro-animations.

### 🌐 Web Version (`app.py`)
- **Modern Web Interface**: DeepSeek-style UI with streaming responses.
- **Conversation History**: Persistent chat threads.
- **Flask Backend**: Lightweight and responsive server.
- **Cross-Platform**: Accessible from any browser on your network.

## 🛠 Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/savishkanishad/jarvis.git
   cd jarvis
   ```

2. **Set up a virtual environment (optional but recommended)**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install flask openai huggingface_hub tkinter
   ```

4. **Environment Variables**:
   For the web version, set your API key:
   - **Windows (cmd)**: `set DEEPSEEK_API_KEY=your_key_here`
   - **Windows (PowerShell)**: `$env:DEEPSEEK_API_KEY="your_key_here"`

## 🖥 Usage

### To start the Desktop Assistant:
```bash
python jarvis.py
```

### To start the Web Assistant:
```bash
python app.py
```
Then visit `http://localhost:5000` in your browser.

## 📝 Available Commands (Desktop)
- `remember my name [name]`
- `what is my name`
- `calc [expression]`
- `search [query]`
- `remind me to [X] at [HH:MM]`
- `note [text]`
- `weather [city]`
- `system info`
- `timer start/stop`

## 📄 License
This project is licensed under the MIT License - see the `LICENSE` file for details.
