import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import os
import json
import requests
import feedparser
import yfinance as yf
from datetime import datetime
from flask import Flask, render_template, Response
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent / ".env", override=True)

app = Flask(__name__)

RSS_FEEDS = [
    ("Yahoo!ファイナンス", "https://news.yahoo.co.jp/rss/topics/business.xml"),
    ("NHKニュース経済",    "https://www.nhk.or.jp/rss/news/cat4.xml"),
    ("Investing.com FX",  "https://jp.investing.com/rss/news_1.rss"),
]

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def get_usdjpy_data() -> dict:
    df = yf.Ticker("USDJPY=X").history(period="5d", interval="1d")
    if df.empty or len(df) < 2:
        raise ValueError("USDJPYデータを取得できませんでした。")
    prev = df.iloc[-2]
    high  = round(float(prev["High"]),  3)
    low   = round(float(prev["Low"]),   3)
    close = round(float(prev["Close"]), 3)
    rng   = round((high - low) * 100, 1)
    fib_range = high - low
    return {
        "high":  high,
        "low":   low,
        "close": close,
        "range": rng,
        "technical": {
            "resistance": high,
            "support":    low,
            "fib_382": round(high - fib_range * 0.382, 3),
            "fib_500": round(high - fib_range * 0.500, 3),
            "fib_618": round(high - fib_range * 0.618, 3),
        }
    }


def get_news() -> list:
    result = []
    for name, url in RSS_FEEDS:
        items = []
        try:
            import warnings
            warnings.filterwarnings("ignore")
            res = requests.get(url, headers=HEADERS, timeout=10, verify=False)
            feed = feedparser.parse(res.content)
            for entry in feed.entries[:3]:
                title = entry.get("title", "").strip()
                link  = entry.get("link", "").strip()
                if title:
                    items.append({"title": title, "link": link})
        except Exception:
            pass
        result.append({"source": name, "items": items})
    return result


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/data")
def data():
    try:
        usdjpy = get_usdjpy_data()
        news   = get_news()
        payload = {
            "usdjpy":     usdjpy,
            "news":       news,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        return Response(
            json.dumps(payload, ensure_ascii=False),
            mimetype="application/json; charset=utf-8"
        )
    except Exception as e:
        return Response(
            json.dumps({"error": str(e)}, ensure_ascii=False),
            status=500,
            mimetype="application/json; charset=utf-8"
        )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
