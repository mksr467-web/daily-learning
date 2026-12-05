"""Reads the RSS feeds and saves 10 recent, non-duplicate stories to news.json."""
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

# category, source, feed address, how many stories
FEEDS = [
    ("India", "The Hindu", "https://www.thehindu.com/news/national/feeder/default.rss", 3),
    ("Business", "The Hindu", "https://www.thehindu.com/business/feeder/default.rss", 3),
    ("World", "BBC News", "https://feeds.bbci.co.uk/news/world/rss.xml", 2),
    ("Tech", "BBC News", "https://feeds.bbci.co.uk/news/technology/rss.xml", 2),
]


def read_feed(category, source, url):
    request = urllib.request.Request(url, headers={"User-Agent": "daily-learning (personal project)"})
    with urllib.request.urlopen(request, timeout=30) as response:
        root = ET.fromstring(response.read().strip())
    stories = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        try:
            date = parsedate_to_datetime((item.findtext("pubDate") or "").strip())
        except (TypeError, ValueError):
            continue  # skip stories without a readable date
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        if title and link.startswith("http"):
            stories.append({"category": category, "source": source, "title": title,
                            "link": link, "date": date.astimezone(timezone.utc).isoformat()})
    return sorted(stories, key=lambda s: s["date"], reverse=True)


def main():
    results = []
    for category, source, url, wanted in FEEDS:
        try:
            stories = read_feed(category, source, url)
            print(f"{category}: found {len(stories)} stories")
        except Exception as error:
            print(f"{category}: FAILED - {error}")
            stories = []
        results.append((stories, wanted))

    chosen, seen = [], set()

    def add(story):
        keys = {story["title"].lower(), story["link"].split("?")[0]}
        if keys & seen:
            return False
        seen.update(keys)
        chosen.append(story)
        return True

    # First take each category's share, then fill any gap from the rest
    for stories, wanted in results:
        count = 0
        for story in stories:
            if count == wanted:
                break
            count += add(story)
    for story in sorted((s for stories, _ in results for s in stories),
                        key=lambda s: s["date"], reverse=True):
        if len(chosen) >= 10:
            break
        add(story)

    if len(chosen) < 10:
        sys.exit(f"Only {len(chosen)} stories found. Keeping the old news.json.")

    chosen.sort(key=lambda s: s["date"], reverse=True)
    with open("news.json", "w", encoding="utf-8") as file:
        json.dump({"updated": datetime.now(timezone.utc).isoformat(), "stories": chosen},
                  file, ensure_ascii=False, indent=2)
    print("Saved 10 stories to news.json")


if __name__ == "__main__":
    main()
