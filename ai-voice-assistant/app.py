"""AI Voice Assistant: the "frontend" (web page).

Run with:  streamlit run app.py
"""

import os
import webbrowser

import streamlit as st
from dotenv import load_dotenv

from assistant import brain, speech
from assistant.commands import HELP_TEXT

load_dotenv()  # reads GEMINI_API_KEY from the .env file, if you made one

st.set_page_config(page_title="AI Voice Assistant", page_icon="🎙️")
st.title("🎙️ AI Voice Assistant")
st.caption('Speak or type. Try "weather in Delhi" or "explain recursion in simple words".')

# st.session_state keeps the chat while the page re-runs
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("Settings")
    env_key = os.getenv("GEMINI_API_KEY", "")
    typed_key = st.text_input(
        "Gemini API key",
        type="password",
        placeholder="Loaded from .env" if env_key else "Paste your key here",
        help="Get a free key at https://aistudio.google.com/apikey",
    )
    api_key = typed_key.strip() or env_key
    language_name = st.selectbox("Voice language", list(speech.LANGUAGES))
    speak_replies = st.toggle("Speak replies", value=True)
    if st.button("Clear chat"):
        st.session_state.messages = []
    with st.expander("What can I say?"):
        st.markdown(HELP_TEXT)

recognition_code, voice_language, voice_accent = speech.LANGUAGES[language_name]


def show(message: dict, autoplay: bool = False) -> None:
    with st.chat_message(message["role"]):
        st.markdown(message["text"])
        if message.get("url"):
            st.link_button(message["url_label"], message["url"])
        if message.get("audio"):
            st.audio(message["audio"], format="audio/mp3", autoplay=autoplay)


for old_message in st.session_state.messages:
    show(old_message)

# One box for both typing and talking (the mic button is inside it)
user_input = st.chat_input("Type, or tap the mic and speak", accept_audio=True)

if user_input:
    text = user_input.text.strip()

    # 1. Voice -> text
    if not text and user_input.audio:
        try:
            with st.spinner("Listening..."):
                text = speech.speech_to_text(user_input.audio, recognition_code)
        except speech.SpeechError as error:
            st.warning(str(error))

    if text:
        user_message = {"role": "user", "text": text}
        show(user_message)

        # 2. Think: built-in command or AI
        with st.spinner("Thinking..."):
            reply = brain.respond(text, st.session_state.messages, api_key)

        # 3. Text -> voice
        audio = None
        voice_failed = False
        if speak_replies:
            try:
                audio = speech.text_to_speech(reply.text, voice_language, voice_accent)
            except Exception:  # no internet, for example: still show the text
                voice_failed = True

        assistant_message = {
            "role": "assistant",
            "text": reply.text,
            "url": reply.url,
            "url_label": reply.url_label,
            "audio": audio,
        }
        st.session_state.messages += [user_message, assistant_message]
        show(assistant_message, autoplay=True)
        if voice_failed:
            st.caption("Voice output is not available right now. Check your internet.")

        if reply.url:
            webbrowser.open(reply.url)  # opens a new tab when run on your own computer
