"""python purrspective.py preview [YYYY-MM-DD]   writes out/YYYY-MM-DD.html and opens it
   python purrspective.py send [YYYY-MM-DD]      emails it
   python purrspective.py daily                  emails today's, unless it already went out
   python purrspective.py check                  tests every cat link"""
import base64
import json
import os
import random
import re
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
DESIGN = HERE / "design"                               # lettering and frames, drawn by tools/draw.py
# page, lettering, collar
LOOKS = [("#0E6B68", "#FFF1DA", "#F0533A"), ("#FFC21A", "#2A1A06", "#D9362B"), ("#FF8D7C", "#3B0D12", "#2F4BD8"),
         ("#2F4BD8", "#FFF4DE", "#FF6F91"), ("#8CE0B4", "#0B3A2A", "#E8432E"), ("#DB3A27", "#FFF1DF", "#1D7F8C"),
         ("#C8A9FF", "#2B1258", "#E0357A")]


def slug(cat: dict) -> str:
    return re.sub(r"[^a-z0-9]+", "-", cat["title"].lower()).strip("-")


def look(cat: dict) -> int:
    return CATS.index(cat) % len(LOOKS)


def pictures(cat: dict) -> dict[str, bytes]:
    return {"top": (DESIGN / f"top-{look(cat)}.png").read_bytes(), "words": (DESIGN / f"{slug(cat)}.png").read_bytes()}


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


def html(cat: dict, src: dict[str, str]) -> str:
    page, ink, _ = LOOKS[look(cat)]
    wide = min(100, round(100 * cat["w"] / cat["h"]))          # tall cats get a white mat instead of a giant picture
    title, thought = escape(cat["title"]), escape(cat["thought"])
    # The gradients look pointless, but they stop Gmail's dark mode from recoloring the page around the pictures.
    fill = f"background-color:{page};background-image:linear-gradient({page},{page})"
    white = "background-color:#ffffff;background-image:linear-gradient(#ffffff,#ffffff)"
    img = "display:block;width:100%;height:auto;border:0"
    alt = f"font-family:Verdana,sans-serif;font-size:24px;font-weight:bold;color:{ink};text-align:center"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title></head>
<body style="margin:0;padding:0;{fill}">
<div style="display:none;max-height:0;overflow:hidden">{thought}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{page}" style="{fill}"><tr>
<td align="center" style="padding:16px 0 20px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px">
<tr><td style="font-size:0;line-height:0"><img src="{src["top"]}" width="600" alt="" style="{img}"></td></tr>
<tr><td style="padding:0 5%;font-size:0;line-height:0">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#FFFFFF" style="{white}"><tr>
<td align="center" style="padding:0 12px;font-size:0;line-height:0"><img src="{src["gif"]}" width="{round(516 * wide / 100)}" alt="{title}" style="{img};width:{wide}%;margin:0 auto;border-radius:10px"></td>
</tr></table></td></tr>
<tr><td style="font-size:0;line-height:0"><img src="{src["words"]}" width="600" alt="{thought}" style="{img};{alt}"></td></tr>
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
            m = EmailMessage()
            files = {"gif": gif, **pictures(cat)}
            ids = {k: make_msgid(domain="purrspective.local") for k in files}
            m["Subject"], m["From"], m["To"] = f"🐾 {cat['title']}", formataddr(("Purrspective", user)), one
            m.set_content(f"{cat['thought']}\n\n{cat['title']}: {cat['url']}\n")
            m.add_alternative(html(cat, {k: f"cid:{i[1:-1]}" for k, i in ids.items()}), subtype="html")
            for k, data in files.items():
                kind = "gif" if k == "gif" else "png"
                m.get_payload()[1].add_related(data, "image", kind, cid=ids[k], filename=f"{k}.{kind}", disposition="inline")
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
        src = {k: "data:image;base64," + base64.b64encode(v).decode() for k, v in {"gif": gif, **pictures(cat)}.items()}
        f.write_text(html(cat, src), encoding="utf-8")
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
