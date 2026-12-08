# 🎙️ AI Voice Assistant

A voice assistant built completely in Python. Speak or type, and it replies on screen and out loud.

## Features

- 🎤 Talk to it using your browser's microphone (English or Hindi)
- 🔊 Spoken replies
- 🧠 Answers general questions with Google Gemini and remembers the recent chat
- ⚡ Built-in skills that need no AI key: time, date, weather, calculator, notes, web search and opening websites
- 🛡️ Friendly error messages instead of crashes

## How it works

```
Your voice ──> speech-to-text ──> built-in command? ── yes ──> run it ──┐
                                         │                              ├──> text + voice reply
                                         no ─────────> Gemini AI ───────┘
```

| Part | Tool used |
| --- | --- |
| Web interface (frontend) | Streamlit |
| Speech to text | SpeechRecognition (Google Web Speech) |
| Text to speech | gTTS |
| AI model | Gemini API (`google-genai`) |
| Database | SQLite |
| Weather data | [Open-Meteo](https://open-meteo.com/) |
| Tests | pytest |

## Setup

You need **Python 3.11 to 3.13** (tested on 3.13) and an internet connection.
On Windows, tick **"Add Python to PATH"** while installing Python.

Open a terminal inside this folder and run:

**Windows (Command Prompt)**

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

**Mac / Linux**

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501. If Streamlit asks for your email the first time, just press Enter.

### Add the free AI key

1. Create a key at https://aistudio.google.com/apikey
2. Paste it in the app's sidebar. To avoid pasting it every time, copy `.env.example` to a new file named `.env` and put the key there.

Never upload your `.env` file to GitHub. It is already listed in `.gitignore`.

## Using it

Tap the mic, speak, then tap the tick ✓. You can also type.

| Say this | It does this |
| --- | --- |
| "What time is it?" | Tells the time |
| "Weather in Delhi" | Live weather |
| "What is 15 percent of 200?" | Calculates |
| "Open YouTube" | Opens the website |
| "Play lofi music on YouTube" | Searches YouTube |
| "Add a note submit assignment" | Saves a note |
| "Show my notes" | Reads your notes |
| "Explain recursion in simple words" | Asks the AI (needs key) |

## Project structure

```
ai-voice-assistant/
├── app.py              # frontend: the web page
├── assistant/          # backend
│   ├── brain.py        # chooses: built-in command or AI
│   ├── commands.py     # time, weather, calculator, notes, search
│   ├── llm.py          # talks to Gemini
│   ├── notes.py        # SQLite database
│   └── speech.py       # voice -> text and text -> voice
├── tests/
└── requirements.txt
```

## Run the tests

```
pip install pytest
python -m pytest
```

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Mic does not work | Allow microphone access, and open the app using `localhost`, not an IP address |
| Recording cannot be processed on a Mac | `brew install flac` |
| "Model was not found" | Put a current model name in `GEMINI_MODEL` inside `.env` |
| PowerShell says scripts are disabled | Use Command Prompt instead |

## Good to know

- Voice recognition and speech use free Google services meant for light use and demos.
- On Gemini's free tier, Google may use what you send to improve its products, so don't share private information. The recent chat is sent with each AI question.
- Notes are saved in `notes.db` on your computer. The app is made for one user: if you host it online, all visitors would share the same notes.

## Ideas to add next

- Reminders at a set time
- Ask questions about your own PDF files (RAG)
- Wake word such as "Hey Assistant"
