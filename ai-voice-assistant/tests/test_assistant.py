"""Run with:  python -m pytest"""

import pytest

from assistant import brain, commands, llm, notes, speech
from assistant.commands import run_command


@pytest.fixture(autouse=True)
def temporary_notes(tmp_path, monkeypatch):
    """Tests must not touch your real notes."""
    monkeypatch.setattr(notes, "DB_PATH", tmp_path / "notes.db")


@pytest.mark.parametrize(
    "question, answer",
    [
        ("what is 25 into 4", "100"),
        ("Calculate 10 plus 5 times 2", "20"),
        ("What is 15 percent of 200?", "30"),
        ("25 x 4", "100"),
        ("what is 7 divided by 2", "3.5"),
        ("what is 1,000 minus 1", "999"),
        ("2 to the power of 10", "1024"),
    ],
)
def test_calculator(question, answer):
    assert run_command(question).text == f"The answer is {answer}."


def test_calculator_edge_cases():
    assert run_command("what is 5 divided by 0").text == "I can't divide by zero."
    assert run_command("what is 9 to the power of 9 to the power of 9") is None


@pytest.mark.parametrize(
    "question",
    [
        "what is the time complexity of merge sort",
        "what is Python",
        "explain recursion",
        "what is a date type in SQL",
        "open the pod bay doors",
        "__import__('os').system('ls')",
    ],
)
def test_other_questions_are_left_for_the_ai(question):
    assert run_command(question) is None


@pytest.mark.parametrize("question", ["What time is it?", "hey buddy, what's the time now"])
def test_time(question):
    assert run_command(question).text.startswith("It's ")


def test_date():
    assert run_command("What is today's date?").text.startswith("Today is ")


def test_open_website():
    assert run_command("Open YouTube").url == "https://www.youtube.com"
    assert run_command("can you open GitHub please").url == "https://github.com"


def test_search():
    youtube = run_command("play lofi music on YouTube")
    assert youtube.url.endswith("search_query=lofi+music")
    google = run_command("search for python tutorials")
    assert google.url.endswith("q=python+tutorials")


def test_notes():
    assert "don't have any notes" in run_command("show my notes").text
    run_command("add a note submit the DSA assignment")
    run_command("remember to call home")
    saved = run_command("read my notes").text
    assert "1. submit the DSA assignment" in saved
    assert "2. call home" in saved
    run_command("delete all my notes")
    assert notes.get_all() == []


def test_weather(monkeypatch):
    class FakeResponse:
        def __init__(self, data):
            self.data = data

        def raise_for_status(self):
            pass

        def json(self):
            return self.data

    def fake_get(url, params, timeout):
        if "geocoding" in url:
            assert params["name"] == "Delhi"
            return FakeResponse({"results": [{"name": "Delhi", "latitude": 28.6, "longitude": 77.2}]})
        current = {"temperature_2m": 21.5, "relative_humidity_2m": 40, "wind_speed_10m": 8}
        return FakeResponse({"current": current})

    monkeypatch.setattr(commands.requests, "get", fake_get)
    assert "In Delhi it is 21.5°C" in run_command("what's the weather in Delhi today?").text


def test_weather_without_internet(monkeypatch):
    def no_internet(*args, **kwargs):
        raise commands.requests.ConnectionError

    monkeypatch.setattr(commands.requests, "get", no_internet)
    assert "couldn't reach" in run_command("weather in Rohtak").text


def test_without_api_key():
    assert "API key" in brain.respond("tell me a story", [], api_key="").text


def test_ai_answers_other_questions(monkeypatch):
    monkeypatch.setattr(llm, "ask_gemini", lambda question, history, key: "AI answer")
    assert brain.respond("tell me a story", [], api_key="key").text == "AI answer"


def test_ai_failure_does_not_crash(monkeypatch):
    class RateLimit(Exception):
        status_code = 429

    def fail(question, history, key):
        raise RateLimit

    monkeypatch.setattr(llm, "ask_gemini", fail)
    assert "usage limit" in brain.respond("tell me a story", [], api_key="key").text


def test_clean_for_speech():
    text = "**Sure!**\n```python\nprint(1)\n```\nSee [the docs](https://x.com)."
    assert speech.clean_for_speech(text) == "Sure! I have put the code on the screen. See the docs."
