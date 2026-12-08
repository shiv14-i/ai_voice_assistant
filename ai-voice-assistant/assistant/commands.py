"""Built-in skills. These work without any AI key.

To add a new skill: write a function that returns a Reply, then add a
(pattern, function) pair to the COMMANDS list near the bottom.
"""

import ast
import datetime as dt
import operator
import re
from dataclasses import dataclass
from urllib.parse import quote_plus

import requests

from assistant import notes


@dataclass
class Reply:
    text: str
    url: str | None = None  # a web page to open, if the command needs one
    url_label: str | None = None  # text on the button that opens it


WEBSITES = {
    "youtube": ("YouTube", "https://www.youtube.com"),
    "google": ("Google", "https://www.google.com"),
    "github": ("GitHub", "https://github.com"),
    "linkedin": ("LinkedIn", "https://www.linkedin.com"),
    "gmail": ("Gmail", "https://mail.google.com"),
    "whatsapp": ("WhatsApp", "https://web.whatsapp.com"),
}

HELP_TEXT = """I can do these without an AI key:

- "What time is it?" or "What is today's date?"
- "Weather in Delhi"
- "Calculate 25 into 4" or "What is 15 percent of 200?"
- "Open YouTube" (also Google, GitHub, LinkedIn, Gmail, WhatsApp)
- "Play lofi music on YouTube" or "Search for Python tutorials"
- "Add a note submit assignment", "Show my notes", "Delete all notes"

With a Gemini key you can ask me anything else."""


# ---------- Simple skills ----------

def greet(match):
    return Reply("Hello! How can I help you?")


def show_help(match):
    return Reply(HELP_TEXT)


def tell_time(match):
    return Reply(f"It's {dt.datetime.now():%I:%M %p}.".replace(" 0", " "))


def tell_date(match):
    today = dt.date.today()
    return Reply(f"Today is {today:%A}, {today.day} {today:%B %Y}.")


# ---------- Websites and search ----------

def open_website(match):
    name, url = WEBSITES[match["site"].lower()]
    return Reply(f"Opening {name}.", url, f"Open {name}")


def search_youtube(match):
    query = match["query"]
    url = f"https://www.youtube.com/results?search_query={quote_plus(query)}"
    return Reply(f"Searching YouTube for {query}.", url, "Open YouTube results")


def search_google(match):
    query = match["query"]
    url = f"https://www.google.com/search?q={quote_plus(query)}"
    return Reply(f"Searching Google for {query}.", url, "Open Google results")


# ---------- Weather (free Open-Meteo API, no key needed) ----------

def weather(match):
    city = match["city"]
    try:
        search = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1},
            timeout=10,
        )
        search.raise_for_status()
        places = search.json().get("results")
        if not places:
            return Reply(f"I couldn't find a place called {city}.")
        place = places[0]

        forecast = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
            },
            timeout=10,
        )
        forecast.raise_for_status()
        now = forecast.json()["current"]
    except (requests.RequestException, KeyError, ValueError):
        return Reply("Sorry, I couldn't reach the weather service. Check your internet.")

    return Reply(
        f"In {place['name']} it is {now['temperature_2m']}°C, "
        f"with {now['relative_humidity_2m']}% humidity "
        f"and wind at {now['wind_speed_10m']} km/h."
    )


def ask_city(match):
    return Reply('Which city? For example, say "weather in Delhi".')


# ---------- Notes ----------

def add_note(match):
    notes.add(match["note"])
    return Reply(f"Saved your note: {match['note']}")


def show_notes(match):
    saved = notes.get_all()
    if not saved:
        return Reply("You don't have any notes yet.")
    numbered = "\n".join(f"{number}. {note}" for number, note in enumerate(saved, 1))
    return Reply(f"Your notes:\n\n{numbered}")


def delete_notes(match):
    notes.delete_all()
    return Reply("All your notes are deleted.")


# ---------- Calculator ----------

MATH_WORDS = [
    (r"multiplied by", "*"),
    (r"divided by", "/"),
    (r"to the power(?: of)?", "**"),
    (r"(?:percent|%) of", "/100*"),
    (r"plus", "+"),
    (r"minus", "-"),
    (r"times|into", "*"),
    (r"(?<=\d)\s*[x×]\s*(?=\d)", "*"),
    (r"÷", "/"),
]

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def evaluate(node):
    """Work out simple arithmetic. Safer than eval(), which can run any code."""
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](evaluate(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        left, right = evaluate(node.left), evaluate(node.right)
        if isinstance(node.op, ast.Pow) and (abs(left) > 1000 or abs(right) > 100):
            raise ValueError("too big")  # something like 9**9**9 would freeze the app
        return OPERATORS[type(node.op)](left, right)
    raise ValueError("not simple arithmetic")


def calculate(text: str) -> Reply | None:
    """Return the answer if the text is a sum, otherwise None."""
    expression = re.sub(r"^(?:calculate|what(?:'s| is)|how much is|solve) ", "", text.lower())
    expression = expression.replace(",", "")
    for words, symbol in MATH_WORDS:
        expression = re.sub(words, symbol, expression)

    only_math = re.fullmatch(r"[\d\s.()+\-*/]+", expression)
    has_operation = re.search(r"\d[\s)]*[+\-*/]", expression)
    if not (only_math and has_operation):
        return None

    try:
        result = evaluate(ast.parse(expression.strip(), mode="eval").body)
        answer = str(result) if isinstance(result, int) else f"{float(result):.10g}"
    except ZeroDivisionError:
        return Reply("I can't divide by zero.")
    except (SyntaxError, ValueError, TypeError, OverflowError):
        return None
    return Reply(f"The answer is {answer}.")


# ---------- Command matching ----------

# The WHOLE sentence has to match a pattern. So "what is the time complexity
# of merge sort" is not treated as "what is the time" and goes to the AI.
COMMANDS = [
    (r"(?:hi|hello|hey)(?: there| assistant| buddy)?", greet),
    (r"help|what can you do", show_help),
    (r"(?:what(?:'s| is) the (?:current )?time|what time is it|tell me the time|time)"
     r"(?: right)?(?: now)?", tell_time),
    (r"(?:what(?:'s| is) (?:the |today's )date|today's date|tell me the date|date"
     r"|(?:what|which) day is (?:it|today))(?: today)?", tell_date),
    (rf"open (?P<site>{'|'.join(WEBSITES)})", open_website),
    (r"(?:play|search(?: for)?) (?P<query>.+) on youtube", search_youtube),
    (r"search youtube for (?P<query>.+)", search_youtube),
    (r"search (?:for )?(?P<query>.+) on google", search_google),
    (r"search (?:google )?for (?P<query>.+)", search_google),
    (r"(?:(?:what|how)(?:'s| is) the )?(?:current )?(?:weather|temperature)(?: like)?"
     r"(?: today| now)? (?:in|at) (?P<city>.+?)(?: today| now| right now)?", weather),
    (r"(?:(?:what|how)(?:'s| is) the )?weather(?: like)?(?: today| now)?", ask_city),
    (r"(?:add (?:a )?note|take a note|make a note|note down|remember)"
     r"(?: that| to)?[: ]+(?P<note>.+)", add_note),
    (r"(?:(?:show|read|list)(?: me)?(?: all)?(?: my)?|what are my|my) notes", show_notes),
    (r"(?:delete|clear|remove) (?:all )?(?:of )?(?:my |the )?notes", delete_notes),
]


def tidy(text: str) -> str:
    """Remove punctuation and polite words so commands are easier to match."""
    text = " ".join(text.replace("’", "'").split()).rstrip(" ?.!")
    text = re.sub(
        r"^(?:(?:hey|hi|hello|ok|okay) (?:assistant|buddy),? )?(?:(?:please|can you|could you) )*",
        "",
        text,
        flags=re.IGNORECASE,
    )
    return re.sub(r",? please$", "", text, flags=re.IGNORECASE)


def run_command(user_text: str) -> Reply | None:
    """Run a built-in command. Returns None if the text is not one."""
    text = tidy(user_text)
    for pattern, function in COMMANDS:
        match = re.fullmatch(pattern, text, flags=re.IGNORECASE)
        if match:
            return function(match)
    return calculate(text)
