"""Asks Gemini for the day's learning content and saves it to content.json.
No news text is sent. The API key is read from the GEMINI_API_KEY secret."""
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

MODEL = "gemini-3.5-flash-lite"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

PROMPT = """Create today's learning practice for an MBA student, in simple English.
Choose topics from business, economics, strategy, product management and technology.
Use established concepts only. No current events or news.
Do NOT repeat or rephrase any of these earlier topics: {past}
Return only JSON in exactly this shape:
{{"topics":[{{"title":"","explanation":"","example":"","question":""}}],
"quiz":[{{"question":"","options":["","",""],"answer":0}}],
"speaking":{{"task":"","points":["","","",""]}},
"expressions":[{{"phrase":"","meaning":"","sentence":""}}]}}
Rules: exactly 3 topics, 3 quiz questions about those topics, 3 expressions.
"answer" is the position of the correct option: 0, 1 or 2. Vary it.
The speaking task must take about 2 minutes."""


def check(data):
    """Stops with an error if the reply does not have the expected shape."""
    assert len(data["topics"]) == len(data["quiz"]) == len(data["expressions"]) == 3
    for t in data["topics"]:
        assert all(isinstance(t[k], str) and t[k] for k in ("title", "explanation", "example", "question"))
    for q in data["quiz"]:
        assert q["question"] and len(q["options"]) == 3 and q["answer"] in (0, 1, 2)
    assert data["speaking"]["task"] and data["speaking"]["points"]
    for e in data["expressions"]:
        assert all(e[k] for k in ("phrase", "meaning", "sentence"))


def ask_gemini(prompt, key):
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"}}
    request = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(request, timeout=90) as response:
        reply = json.load(response)
    parts = reply["candidates"][0]["content"]["parts"]
    return json.loads("".join(p.get("text", "") for p in parts))


def main():
    today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
    try:
        with open("content.json", encoding="utf-8") as file:
            old = json.load(file)
    except FileNotFoundError:
        old = {}
    if old.get("date") == today:
        print("Today's content already exists. Nothing to do.")
        return
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        sys.exit("GEMINI_API_KEY is missing. Add it in GitHub Secrets.")
    past = old.get("past_topics", [])
    try:
        data = ask_gemini(PROMPT.format(past=", ".join(past) or "none"), key)
        check(data)
    except urllib.error.HTTPError as error:
        sys.exit(f"Gemini error {error.code}: {error.read().decode()[:500]}")
    except Exception as error:
        sys.exit(f"Could not use the reply: {type(error).__name__} {error}")
    data["date"] = today
    data["past_topics"] = past + [t["title"] for t in data["topics"]]
    with open("content.json", "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    print("Saved content.json:", ", ".join(t["title"] for t in data["topics"]))


if __name__ == "__main__":
    main()
