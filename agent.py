import os
import re
import sys
import json
import time
import urllib.request
import urllib.error
from datetime import datetime
import feedparser
import schedule
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()

AI_PROVIDER = os.getenv("AI_PROVIDER", "gemini").strip().lower()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

gemini_client = None
if GEMINI_API_KEY:
    gemini_client = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(api_version="v1beta", timeout=45000),
    )

if not gemini_client and not GROQ_API_KEY:
    print("[XƏTA] .env faylında nə GEMINI_API_KEY, nə də GROQ_API_KEY tapıldı.")
    sys.exit(1)

RSS_FEEDS = [
    "https://feeds.bbci.co.uk/sport/rss.xml",
    "https://feeds.bbci.co.uk/news/business/rss.xml",
    "https://feeds.bbci.co.uk/news/technology/rss.xml",
]

SEEN_FILE = "seen_news.json"
RECOMMENDATIONS_FILE = "recommendations.json"


def send_telegram_message(text: str) -> bool:
    """Telegram Bot API vasitəsilə mesaj göndərir."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("[Telegram Xəbərdarlıq] TELEGRAM_BOT_TOKEN və ya TELEGRAM_CHAT_ID təyin edilməyib.")
        return False

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = json.dumps({
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "disable_web_page_preview": False,
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            if result.get("ok"):
                print("[Telegram] Bildiriş uğurla göndərildi.")
                return True
            print(f"[Telegram Xəta] Cavab: {result}")
            return False
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        print(f"[Telegram HTTP Xətası] {e.code} -> {err_body}")
        return False
    except Exception as e:
        print(f"[Telegram Bağlantı Xətası] -> {e}")
        return False


def format_telegram_alert(rec: dict) -> str:
    """Tövsiyə obyektini oxunaqlı Telegram mesajına çevirir."""
    link_part = f"\n🔗 Link: {rec['url']}" if rec.get("url") else ""
    return (
        f"📊 YENİ BANK TÖVSİYƏSİ ({rec['importance_score']}/10)\n\n"
        f"📰 Xəbər: {rec['event']}{link_part}\n\n"
        f"💡 Səbəb: {rec['reason']}\n\n"
        f"🎯 Seqment: {rec['target_segment']}\n"
        f"🏦 Bank məhsulu: {rec['bank_product']}\n\n"
        f"📲 Push mətni:\n\"{rec['push_message']}\""
    )


def load_seen_news() -> set[str]:
    if not os.path.exists(SEEN_FILE):
        return set()
    with open(SEEN_FILE, "r", encoding="utf-8") as f:
        try:
            return set(json.load(f))
        except json.JSONDecodeError:
            return set()


def save_seen_news(seen: set[str]) -> None:
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(list(seen), f, ensure_ascii=False, indent=2)


def save_recommendations(new_items: list[dict]) -> None:
    if not new_items:
        return

    existing = []
    if os.path.exists(RECOMMENDATIONS_FILE):
        with open(RECOMMENDATIONS_FILE, "r", encoding="utf-8") as f:
            try:
                existing = json.load(f)
            except json.JSONDecodeError:
                existing = []

    existing.extend(new_items)
    with open(RECOMMENDATIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)


def fetch_news(urls: list[str], limit_per_feed: int = 2) -> list[dict]:
    """Hər RSS mənbəyindən başlıq və link qaytarır."""
    items = []
    seen_titles = set()
    for url in urls:
        try:
            feed = feedparser.parse(url, agent="Mozilla/5.0")
            for entry in feed.entries[:limit_per_feed]:
                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                if title and title not in seen_titles:
                    seen_titles.add(title)
                    items.append({"title": title, "url": link})
        except Exception as e:
            print(f"[RSS xətası] {url} -> {e}")
    return items


def build_batch_prompt(events: list[dict]) -> str:
    numbered_events = "\n".join(f"{i + 1}. {ev['title']}" for i, ev in enumerate(events))
    return f"""
Sən bank və trend analitikası üzrə AI agentsən.
Aşağıdakı xəbər siyahısının HƏR BİRİNİ ayrı-ayrılıqda analiz et və nəticəni YALNIZ JSON array kimi qaytar.

Hər element üçün bu açarlar olsun:
- index: xəbərin sıra nömrəsi (1-dən başlayan tam ədəd)
- importance_score: 1-dən 10-a qədər tam ədəd (müştəri davranışı, xərcləmə və maliyyə marağı baxımından vaciblik)
- reason: vaciblik balının qısa səbəbi (Azərbaycan dilində)
- target_segment: ən uyğun müştəri seqmenti (Azərbaycan dilində)
- bank_product: uyğun bank məhsulu (Azərbaycan dilində)
- push_message: müştəriyə göndərilə biləcək 1 cümləlik push bildiriş mətni (Azərbaycan dilində)

Xəbərlər:
{numbered_events}
"""


def parse_json_array(raw_text: str) -> list[dict]:
    cleaned = raw_text.strip()
    match = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.DOTALL)
    if match:
        cleaned = match.group(1).strip()

    parsed = json.loads(cleaned)
    if isinstance(parsed, dict):
        for key in ("results", "items", "news", "data"):
            if key in parsed and isinstance(parsed[key], list):
                return parsed[key]
    if isinstance(parsed, list):
        return parsed
    return []


def call_gemini_batch(prompt: str, max_retries: int = 2) -> list[dict]:
    if not gemini_client:
        raise RuntimeError("GEMINI_API_KEY təyin edilməyib.")

    for attempt in range(1, max_retries + 1):
        try:
            print(f"Gemini sorğusu göndərilir ({GEMINI_MODEL}, cəhd {attempt}/{max_retries})...")
            response = gemini_client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.2,
                ),
            )
            print("Gemini cavabı alındı, JSON emal olunur...")
            return parse_json_array(response.text)

        except Exception as e:
            err_text = str(e)
            print(f"[DEBUG Gemini] {type(e).__name__}: {err_text[:250]}")
            if "429" in err_text or "RESOURCE_EXHAUSTED" in err_text:
                raise
            is_temp = any(k in err_text.lower() for k in ["503", "unavailable", "timeout", "deadline"])
            if is_temp and attempt < max_retries:
                time.sleep(attempt * 4)
                continue
            raise

    return []


def call_groq_batch(prompt: str, max_retries: int = 2) -> list[dict]:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY təyin edilməyib.")

    url = "https://api.groq.com/openai/v1/chat/completions"
    body = json.dumps({
        "model": GROQ_MODEL,
        "temperature": 0.2,
        "messages": [
            {
                "role": "system",
                "content": "Yalnız etibarlı JSON array qaytar. Əlavə izah və ya markdown mətn yazma.",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
    }).encode("utf-8")

    for attempt in range(1, max_retries + 1):
        try:
            print(f"Groq sorğusu göndərilir ({GROQ_MODEL}, cəhd {attempt}/{max_retries})...")
            req = urllib.request.Request(
                url,
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                    "User-Agent": "Mozilla/5.0",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                raw_text = data["choices"][0]["message"]["content"]
                print("Groq cavabı alındı, JSON emal olunur...")
                return parse_json_array(raw_text)

        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            print(f"[DEBUG Groq HTTP {e.code}] {err_body[:250]}")
            if e.code in (429, 503) and attempt < max_retries:
                time.sleep(attempt * 4)
                continue
            raise RuntimeError(f"Groq HTTP {e.code}: {err_body[:200]}")

        except Exception as e:
            print(f"[DEBUG Groq] {type(e).__name__}: {str(e)[:250]}")
            if attempt < max_retries:
                time.sleep(attempt * 4)
                continue
            raise

    return []


def analyze_events_batch(events: list[dict]) -> list[dict]:
    """Əsas provayderlə analiz edir, alınmasa digər provayderə keçir."""
    prompt = build_batch_prompt(events)

    primary = AI_PROVIDER if AI_PROVIDER in ("gemini", "groq") else "gemini"
    secondary = "groq" if primary == "gemini" else "gemini"

    runners = {
        "gemini": (call_gemini_batch, gemini_client is not None),
        "groq": (call_groq_batch, bool(GROQ_API_KEY)),
    }

    primary_fn, primary_ok = runners[primary]
    secondary_fn, secondary_ok = runners[secondary]

    if primary_ok:
        try:
            return primary_fn(prompt)
        except Exception as e:
            print(f"[{primary.upper()} alınmadı] -> {e}")
            if secondary_ok:
                print(f"[{secondary.upper()} ehtiyat provayderinə keçilir...]")
                return secondary_fn(prompt)
            raise

    if secondary_ok:
        return secondary_fn(prompt)

    raise RuntimeError("Heç bir AI provayder aktiv deyil.")


def run_agent(min_score: int = 7, max_events_per_run: int = 6):
    print("\n" + "#" * 50)
    print(f"AGENT İŞƏ DÜŞDÜ ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')}) | Əsas: {AI_PROVIDER}")
    print("#" * 50)

    seen = load_seen_news()
    all_items = fetch_news(RSS_FEEDS, limit_per_feed=2)
    new_items = [item for item in all_items if item["title"] not in seen][:max_events_per_run]

    print(f"Cəmi {len(all_items)} xəbər tapıldı, {len(new_items)} ədədi yeni və emal olunacaq.\n")

    if not new_items:
        print("Analiz olunacaq yeni xəbər yoxdur.\n")
        return

    try:
        analyses = analyze_events_batch(new_items)
    except Exception as e:
        print(f"[Batch analiz xətası] {type(e).__name__} -> {e}")
        print("Xəbərlər seen_news.json-a yazılmadı ki, növbəti cəhddə yenidən yoxlansın.")
        return

    seen.update(item["title"] for item in new_items)
    save_seen_news(seen)

    index_map = {}
    for item in analyses:
        try:
            idx = int(item.get("index", 0)) - 1
            if 0 <= idx < len(new_items):
                index_map[idx] = item
        except (ValueError, TypeError, AttributeError):
            continue

    saved_recs = []
    for idx, src_item in enumerate(new_items):
        data = index_map.get(idx)
        if not data:
            continue

        try:
            score = int(data.get("importance_score", 0))
        except (ValueError, TypeError):
            score = 0

        if score >= min_score:
            rec = {
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "event": src_item["title"],
                "url": src_item.get("url", ""),
                "importance_score": score,
                "reason": data.get("reason", ""),
                "target_segment": data.get("target_segment", ""),
                "bank_product": data.get("bank_product", ""),
                "push_message": data.get("push_message", ""),
            }
            saved_recs.append(rec)

            print("=" * 50)
            print(f"XƏBƏR: {rec['event']}")
            if rec["url"]:
                print(f"LİNK: {rec['url']}")
            print(f"VACİBLİK BALI: {rec['importance_score']}/10")
            print(f"SƏBƏB: {rec['reason']}")
            print(f"SEQMENT: {rec['target_segment']}")
            print(f"BANK MƏHSULU: {rec['bank_product']}")
            print(f"PUSH MƏTNİ: {rec['push_message']}")

            send_telegram_message(format_telegram_alert(rec))

    save_recommendations(saved_recs)
    print("\n" + "=" * 50)
    print(f"Yekun: {len(new_items)} yeni xəbərdən {len(saved_recs)} ədədi {min_score}+ bal topladı.\n")


def test_telegram():
    """AI API istifadə etmədən Telegram bağlantısını test edir."""
    sample = {
        "event": "Test xəbəri: Texnologiya səhmlərində dalğalanma",
        "url": "https://www.bbc.com/news/business",
        "importance_score": 8,
        "reason": "Bu, Telegram bot bağlantısını yoxlamaq üçün test bildirişidir.",
        "target_segment": "İnvestorlar və aktiv kart istifadəçiləri",
        "bank_product": "İnvestisiya hesabı və cashback kartı",
        "push_message": "Bazarlardakı yenilikləri izləyin və fürsətləri dəyərləndirin!",
    }
    send_telegram_message(format_telegram_alert(sample))


def start_scheduler():
    schedule.every().day.at("09:30").do(run_agent, min_score=7, max_events_per_run=6)
    schedule.every().day.at("14:30").do(run_agent, min_score=7, max_events_per_run=6)
    schedule.every().day.at("19:30").do(run_agent, min_score=7, max_events_per_run=6)

    print("Zamanlayıcı aktivdir (09:30, 14:30, 19:30). Çıxmaq üçün Ctrl+C bas.")
    while True:
        schedule.run_pending()
        time.sleep(10)


if __name__ == "__main__":
    if "--test-telegram" in sys.argv:
        test_telegram()
    elif "--once" in sys.argv:
        run_agent(min_score=7, max_events_per_run=6)
    else:
        start_scheduler()