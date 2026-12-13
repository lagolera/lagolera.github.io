#!/usr/bin/env python3
"""Publica en un canal de Telegram las noticias nuevas de news.json (solo librería estándar)."""
import json, os, time, html, urllib.request, urllib.parse
from pathlib import Path

SITE_URL = "https://lagolera.github.io"
MAX_PER_RUN = 2          # máximo de noticias por ejecución (cada 30 min)
MAX_AGE_HOURS = 3        # ignora noticias más viejas que esto

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
DRY = os.environ.get("DRY_RUN") == "1"
ROOT = Path(__file__).parent
NEWS, SENT = ROOT / "news.json", ROOT / "posted.json"

def send(text):
    if DRY:
        print("[prueba]", text.replace("\n", " | ")); return True
    data = urllib.parse.urlencode({"chat_id": CHAT, "text": text, "parse_mode": "HTML",
                                   "disable_web_page_preview": "true"}).encode()
    try:
        urllib.request.urlopen(f"https://api.telegram.org/bot{TOKEN}/sendMessage", data, timeout=20)
        return True
    except Exception as e:
        print("[!] Telegram:", e); return False

def main():
    if not DRY and (not TOKEN or not CHAT):
        print("Telegram sin configurar: se omite."); return
    if not NEWS.exists():
        print("No hay news.json"); return
    news = sorted(json.loads(NEWS.read_text(encoding="utf-8")), key=lambda n: n["ts"])
    first_run = not SENT.exists()
    sent = json.loads(SENT.read_text()) if not first_run else []
    if first_run:  # primera vez: marca todo como enviado para no inundar el canal
        sent = [n["link"] for n in news[:-MAX_PER_RUN]]
    fresh = [n for n in news if n["link"] not in sent and time.time() - n["ts"] < MAX_AGE_HOURS * 3600]
    count = 0
    for n in fresh[-MAX_PER_RUN:]:
        msg = (f"⚽ <b>{html.escape(n['title'])}</b>\n"
               f"<i>Fuente: {html.escape(n['source'])}</i>\n\n"
               f"👉 Más noticias en LaGolera: {SITE_URL}")
        if send(msg):
            sent.append(n["link"]); count += 1; time.sleep(2)
    for n in fresh[:-MAX_PER_RUN]:  # las que sobran no se publican después
        sent.append(n["link"])
    if not DRY:
        SENT.write_text(json.dumps(sent[-500:]))
    print(f"Telegram: {count} publicadas")

if __name__ == "__main__":
    main()
