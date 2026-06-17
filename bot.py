import os
import feedparser
import requests
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
GNEWS_API_KEY = os.getenv("GNEWS_API_KEY")
NEWSAPI_KEY = os.getenv("NEWSAPI_KEY")

RSS_FEEDS = [
    # International News
    "https://feeds.bbci.co.uk/news/rss.xml",
    "https://rss.cnn.com/rss/edition.rss",
    "https://feeds.reuters.com/reuters/topNews",
    "https://feeds.apnews.com/apnews/topnews",
    "https://feeds.bloomberg.com/markets/news.rss",
    "https://feeds.theguardian.com/theguardian/world/rss",
    
    # Nigeria News
    "https://punchng.com/feed/",
    "https://www.vanguardngr.com/feed/",
    "https://www.channelstv.com/feed/",
    "https://www.premiumtimesng.com/feed",
    "https://www.thecableng.com/feed/",
    "https://dailypost.ng/feed/",
    
    # Sports News
    "https://feeds.espn.com/feeds/site/espn/global/en/news/rss.xml",
    "https://www.bbc.com/sport/football/rss.xml",
    "https://feeds.skysports.com/skysports/football/rss.xml",
    
    # Business & Tech
    "https://feeds.techcrunch.com/techcrunch/",
    "https://feeds.theverge.com/feed",
    "https://feeds.bloomberg.com/technology.rss",
]

SENT_FILE = "sent_news.txt"

def load_sent():
    if not os.path.exists(SENT_FILE):
        return set()

    with open(SENT_FILE, "r", encoding="utf-8") as f:
        return set(line.strip() for line in f)

def save_sent(sent):
    with open(SENT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(sent))

def telegram_send(text, image_url=None):
    url_msg = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    url_photo = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"

    try:
        if image_url:
            # Send with image
            response = requests.post(
                url_photo,
                json={
                    "chat_id": CHAT_ID,
                    "photo": image_url,
                    "caption": text,
                    "parse_mode": "HTML"
                },
                timeout=30
            )
            print(f"Sent with image: {text[:50]}... | Status: {response.status_code}")
        else:
            # Send text only
            response = requests.post(
                url_msg,
                json={
                    "chat_id": CHAT_ID,
                    "text": text,
                    "disable_web_page_preview": True
                },
                timeout=30
            )
            print(f"Sent: {text[:50]}... | Status: {response.status_code}")
        
        if response.status_code != 200:
            print(f"Error response: {response.text}")
    except Exception as e:
        print(f"Telegram error: {e}")

def rss_news():
    headlines = []

    for feed in RSS_FEEDS:
        try:
            parsed = feedparser.parse(feed)
            count = len(parsed.entries[:10])

            for entry in parsed.entries[:10]:
                image_url = None
                # Try to get image from various fields
                if hasattr(entry, 'media_content') and entry.media_content:
                    image_url = entry.media_content[0].get('url')
                elif hasattr(entry, 'image'):
                    image_url = entry.image.get('url')
                elif hasattr(entry, 'enclosures') and entry.enclosures:
                    for enc in entry.enclosures:
                        if 'image' in enc.type:
                            image_url = enc.href
                            break
                
                headlines.append(
                    {
                        "title": entry.title.strip(),
                        "source": parsed.feed.get("title", "RSS"),
                        "image": image_url,
                        "link": entry.get("link", "")
                    }
                )
            print(f"RSS {feed[-30:]}: {count} articles")
        except Exception as e:
            print(f"RSS error {feed[-30:]}: {e}")

    return headlines

def gnews():
    try:
        url = (
            f"https://gnews.io/api/v4/top-headlines"
            f"?lang=en&max=10&token={GNEWS_API_KEY}"
        )

        data = requests.get(url, timeout=30).json()
        articles = [
            {
                "title": a["title"],
                "source": "GNews",
                "image": a.get("image"),
                "link": a.get("url", "")
            }
            for a in data.get("articles", [])
        ]
        print(f"GNews: {len(articles)} articles")
        return articles
    except Exception as e:
        print(f"GNews error: {e}")
        return []

def newsapi():
    try:
        url = (
            "https://newsapi.org/v2/top-headlines"
            f"?language=en&pageSize=10&apiKey={NEWSAPI_KEY}"
        )

        data = requests.get(url, timeout=30).json()
        articles = [
            {
                "title": a["title"],
                "source": "NewsAPI",
                "image": a.get("urlToImage"),
                "link": a.get("url", "")
            }
            for a in data.get("articles", [])
        ]
        print(f"NewsAPI: {len(articles)} articles")
        return articles
    except Exception as e:
        print(f"NewsAPI error: {e}")
        return []

def main():
    sent = load_sent()
    print(f"Already sent: {len(sent)} headlines")

    news = rss_news()
    news += gnews()
    news += newsapi()
    print(f"Total fetched: {len(news)} headlines")

    seen = set()
    unique_news = []

    for item in news:
        title = item["title"]

        if title.lower() not in seen:
            seen.add(title.lower())
            unique_news.append(item)

    print(f"Unique headlines: {len(unique_news)}")
    posted = 0

    for item in unique_news:
        if item["title"] in sent:
            print(f"Skipped (already sent): {item['title'][:40]}...")
            continue

        message = (
            f"🚨 <b>BREAKING</b>\n\n"
            f"<b>{item['title']}</b>\n\n"
            f"📰 Source: {item['source']}"
        )

        telegram_send(message, item.get("image"))

        sent.add(item["title"])

        posted += 1

        if posted >= 7:
            break

    print(f"Posted: {posted} new headlines")
    save_sent(sent)

if __name__ == "__main__":
    main()
