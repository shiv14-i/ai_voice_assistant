"""Asks Google's Gemini AI anything that is not a built-in command."""

import datetime as dt
import os

from google import genai

DEFAULT_MODEL = "gemini-3.8-flash"

INSTRUCTIONS = (
    "You are a friendly voice assistant. Your replies are read aloud, so keep them "
    "short (2 to 4 sentences) and in plain text, unless the user asks for detail. "
    "If the user asks for code, put it in a code block. "
    "Reply in the language of the user's latest message."
)


def ask_gemini(question: str, history: list[dict], api_key: str) -> str:
    """Send the question, plus the recent chat so Gemini remembers the context."""
    if history:
        chat = "\n".join(f"{m['role']}: {m['text'][:1500]}" for m in history[-8:])
        question = f"Chat so far:\n{chat}\n\nReply to this new message: {question}"

    client = genai.Client(api_key=api_key)
    interaction = client.interactions.create(
        model=os.getenv("GEMINI_MODEL") or DEFAULT_MODEL,
        input=question,
        system_instruction=f"{INSTRUCTIONS} It is now {dt.datetime.now():%d %B %Y, %I:%M %p}.",
        store=False,  # don't keep the conversation saved for later on Google's side
    )
    return interaction.output_text


def explain_error(error: Exception) -> str:
    """Turn an API error into a message a person can act on."""
    code = getattr(error, "status_code", None)
    if code in (400, 401, 403):
        return "Gemini rejected the request. Please check that your API key is correct."
    if code == 404:
        return "That Gemini model was not found. Set a newer GEMINI_MODEL in your .env file."
    if code == 429:
        return "You have hit the free usage limit. Wait a minute and try again."
    return f"Sorry, I couldn't reach Gemini ({type(error).__name__}). Check your internet."
