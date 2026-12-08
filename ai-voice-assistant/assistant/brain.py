"""Decides who answers: a built-in command or the AI."""

import logging

from assistant import llm
from assistant.commands import Reply, run_command

NO_KEY_MESSAGE = (
    "I need a free Gemini API key to answer that. Add it in the sidebar, "
    "or say 'help' to see what I can do without it."
)


def respond(text: str, history: list[dict], api_key: str | None) -> Reply:
    reply = run_command(text)
    if reply:
        return reply

    if not api_key:
        return Reply(NO_KEY_MESSAGE)

    try:
        answer = llm.ask_gemini(text, history, api_key)
    except Exception as error:  # the app should never crash because the AI failed
        logging.getLogger(__name__).warning("Gemini request failed: %s", error)
        return Reply(llm.explain_error(error))
    return Reply(answer or "Sorry, I don't have an answer for that.")
