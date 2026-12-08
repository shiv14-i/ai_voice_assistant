"""Speech-to-text (your voice -> words) and text-to-speech (words -> voice)."""

import io
import re

import speech_recognition as sr
from gtts import gTTS

# Name shown in the app: (speech recognition code, voice language, voice accent)
LANGUAGES = {
    "English (India)": ("en-IN", "en", "co.in"),
    "English (US)": ("en-US", "en", "com"),
    "Hindi": ("hi-IN", "hi", "co.in"),
}


class SpeechError(Exception):
    """Carries a message that can be shown to the user."""


def speech_to_text(audio_file, language_code: str) -> str:
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(audio_file) as source:
            audio = recognizer.record(source)
        return recognizer.recognize_google(audio, language=language_code)
    except sr.UnknownValueError:
        raise SpeechError("I couldn't understand that. Please speak again, closer to the mic.")
    except sr.RequestError:
        raise SpeechError("I couldn't reach the speech service. Check your internet.")
    except (OSError, ValueError) as error:
        raise SpeechError(f"I couldn't process that recording: {error}")


def clean_for_speech(text: str) -> str:
    """Remove things that sound strange when read aloud (code, links, symbols)."""
    text = re.sub(r"```.*?```", " I have put the code on the screen. ", text, flags=re.DOTALL)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)  # [label](link) -> label
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"^\s*[-•]\s+", "", text, flags=re.MULTILINE)  # bullet points
    text = text.replace(" * ", " times ")
    text = re.sub(r"[*_#`>|]", "", text)
    return " ".join(text.split())


def text_to_speech(text: str, language: str, accent: str) -> bytes:
    """Return the spoken reply as MP3 data (needs internet)."""
    buffer = io.BytesIO()
    gTTS(text=clean_for_speech(text), lang=language, tld=accent).write_to_fp(buffer)
    return buffer.getvalue()
