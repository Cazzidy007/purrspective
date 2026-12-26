"""python purrspective.py preview [YYYY-MM-DD]   writes out/YYYY-MM-DD.html and opens it
   python purrspective.py send [YYYY-MM-DD]      emails it
   python purrspective.py daily                  emails today's, unless it already went out
   python purrspective.py check                  tests every cat link"""
import base64
import json
import os
import random
import smtplib
import sys
import urllib.request
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
SENT = HERE / "last-sent.txt"
ZONE = ZoneInfo("America/Chicago")
START = date(2026, 12, 25)
CATS = json.loads((HERE / "cats.json").read_text(encoding="utf-8"))
PINNED = {c["on"]: c for c in CATS if "on" in c}        # holiday cats, "MM-DD"
REGULARS = [c for c in CATS if "on" not in c]
# page, ink, accent: one per weekday
COLORS = [("#FFE8A3", "#3B2A00", "#8A5A00"), ("#FFD6C9", "#431407", "#A3391A"), ("#CDEFD9", "#0B3320", "#1B6B43"),
          ("#CFE6FF", "#0B2747", "#1F5C9E"), ("#E3D9FF", "#2A1557", "#6440B5"), ("#FFD3E4", "#470B28", "#A82963"),
          ("#FFDDB0", "#40230A", "#995012")]


def lineup(day: date) -> list[dict]:
    """The day's cat first, then stand-ins in case its link is dead. No repeats until every cat has had a turn."""
    days = (START + timedelta(n) for n in range((day - START).days))
    turn, spot = divmod(sum(f"{d:%m-%d}" not in PINNED for d in days), len(REGULARS))
    order = REGULARS[:]
    if turn:
        random.Random(turn).shuffle(order)
    order = order[spot:] + order[:spot][::-1]
    special = PINNED.get(f"{day:%m-%d}")
    return [special, *order[1:]] if special else order


def fetch(cat: dict) -> bytes:
    req = urllib.request.Request(cat["url"], headers={"User-Agent": "Mozilla/5.0 (purrspective daily cat)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if data[:4] != b"GIF8":
        raise ValueError("not a GIF")
    return data


def pick(day: date) -> tuple[dict, bytes]:
    for cat in lineup(day)[:8]:
        try:
            return cat, fetch(cat)
        except Exception as e:
            print(f"::warning::Skipped '{cat['title']}': {e}")
    sys.exit("No cat could be reached. That is a sad day. Run it again later.")


def html(cat: dict, day: date, src: str) -> str:
    page, ink, accent = COLORS[day.weekday()]
    w = min(500, round(cat["w"] * 1.7), round(460 * cat["w"] / cat["h"]))
    font = "font-family:Calibri,Carlito,'Segoe UI',Helvetica,Arial,sans-serif"
    title, thought = escape(cat["title"]), escape(cat["thought"])
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title></head>
<body style="margin:0;padding:0;background:{page}">
<div style="display:none;max-height:0;overflow:hidden">{thought}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="{page}" style="background:{page}"><tr>
<td align="center" style="padding:32px 16px 40px">
<table role="presentation" cellpadding="0" cellspacing="0" style="max-width:560px;width:100%">
<tr><td align="center" style="{font};font-size:16px;color:{accent};padding-bottom:20px">
<b>Purrspective</b> &nbsp;&#128062;&nbsp; {day:%A, %B} {day.day}</td></tr>
<tr><td align="center">
<table role="presentation" cellpadding="0" cellspacing="0" bgcolor="#FFFFFF" style="background:#ffffff;border-radius:18px">
<tr><td style="padding:14px 14px 0"><img src="{src}" width="{w}" alt="{title}" style="display:block;width:{w}px;max-width:100%;height:auto;border-radius:8px"></td></tr>
<tr><td align="center" style="{font};font-size:18px;color:#5a5a5a;padding:11px 14px 14px">{title}</td></tr>
</table></td></tr>
<tr><td align="center" style="{font};font-size:29px;line-height:1.3;font-weight:bold;color:{ink};padding:28px 8px 0">{thought}</td></tr>
<tr><td align="center" style="{font};font-size:14px;color:{accent};padding-top:26px">A real cat, on the internet since at least {cat["year"]}.</td></tr>
</table></td></tr></table></body></html>"""


def send(day: date) -> None:
    user, password = os.environ.get("EMAIL_USER"), os.environ.get("EMAIL_APP_PASSWORD")
    if not (user and password):
        sys.exit("Missing EMAIL_USER or EMAIL_APP_PASSWORD. See README.md.")
    to = [a.strip() for a in (os.environ.get("EMAIL_TO") or user).split(",") if a.strip()]
    cat, gif = pick(day)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as s:
        s.login(user, password.replace(" ", ""))
        for one in to:
            m, cid = EmailMessage(), make_msgid(domain="purrspective.local")
            m["Subject"], m["From"], m["To"] = f"🐾 {cat['title']}", formataddr(("Purrspective", user)), one
            m.set_content(f"{cat['thought']}\n\n{cat['title']}: {cat['url']}\n")
            m.add_alternative(html(cat, day, f"cid:{cid[1:-1]}"), subtype="html")
            m.get_payload()[1].add_related(gif, "image", "gif", cid=cid, filename="cat.gif", disposition="inline")
            s.send_message(m)
    print(f"Sent '{cat['title']}' to {len(to)} reader(s)")


def main(argv: list[str]) -> None:
    command = argv[0] if argv else "preview"
    day = date.fromisoformat(argv[1]) if len(argv) > 1 and argv[1] else datetime.now(ZONE).date()
    if command == "send":
        send(day)
    elif command == "daily":
        if SENT.exists() and SENT.read_text().strip() == str(day):
            return print(f"Already sent for {day}.")
        send(day)
        SENT.write_text(f"{day}\n")
    elif command == "preview":
        cat, gif = pick(day)
        f = HERE / "out" / f"{day}.html"
        f.parent.mkdir(exist_ok=True)
        f.write_text(html(cat, day, "data:image/gif;base64," + base64.b64encode(gif).decode()), encoding="utf-8")
        print(f"{cat['title']}: {cat['thought']}\n{f}")
        if sys.stdout.isatty():
            webbrowser.open(f.as_uri())
    elif command == "check":
        def test(cat):
            try:
                fetch(cat)
            except Exception as e:
                return f"{cat['title']}: {e}"
        with ThreadPoolExecutor(8) as pool:
            dead = [r for r in pool.map(test, CATS) if r]
        print(f"{len(CATS) - len(dead)} of {len(CATS)} cats are reachable.", *dead, sep="\n")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
