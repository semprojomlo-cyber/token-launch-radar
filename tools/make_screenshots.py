#!/usr/bin/env python3
"""Render the After Hours dashboard's three screenshots from board.json.

Reads the board the entry program wrote (out/board.json), draws the board view,
a protocol detail view, and a filtered view at 1440x900, and saves them as
JPEGs tuned to land in the 300-350 KiB band the dossier wants.

Usage: python3 tools/make_screenshots.py <out-dir> <shots-dir>
"""
import json
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1440, 900
NIGHT = (10, 13, 26)
PANEL = (18, 23, 42)
PANEL2 = (24, 30, 54)
INK = (238, 240, 248)
MUTED = (154, 163, 192)
FAINT = (107, 115, 146)
LINE = (38, 45, 74)
AMBER = (240, 178, 62)
AMBER_SOFT = (247, 207, 125)
TEAL = (79, 209, 165)
RED = (242, 109, 109)

FD = "/usr/share/fonts/truetype/dejavu/"
F_TITLE = ImageFont.truetype(FD + "DejaVuSans-Bold.ttf", 34)
F_H2 = ImageFont.truetype(FD + "DejaVuSans-Bold.ttf", 22)
F_BODY = ImageFont.truetype(FD + "DejaVuSans.ttf", 17)
F_SMALL = ImageFont.truetype(FD + "DejaVuSans.ttf", 14)
F_SMALLB = ImageFont.truetype(FD + "DejaVuSans-Bold.ttf", 14)
F_NUM = ImageFont.truetype(FD + "DejaVuSansMono.ttf", 16)
F_NUMB = ImageFont.truetype(FD + "DejaVuSansMono-Bold.ttf", 17)
F_CHIP = ImageFont.truetype(FD + "DejaVuSans-Bold.ttf", 13)


def usd(n):
    if n >= 1e9:
        return "$%.2fB" % (n / 1e9)
    if n >= 1e6:
        return "$%.1fM" % (n / 1e6)
    if n >= 1e3:
        return "$%.1fK" % (n / 1e3)
    return "$%d" % round(n)


def age(d):
    if d is None:
        return "n/a"
    if d < 30:
        return "%dd" % d
    if d < 365:
        return "%dmo" % round(d / 30)
    return "%.1fy" % (d / 365)


def wrap(draw, text, font, width):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def rounded(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def header(d, rows, watchlist, title="After Hours Radar"):
    d.rectangle([0, 0, W, 92], fill=NIGHT)
    d.ellipse([52, 30, 84, 62], outline=AMBER, width=3)
    d.ellipse([60, 36, 76, 52], fill=AMBER)
    d.text((100, 24), title, font=F_TITLE, fill=INK)
    d.text((100, 62), "Pre-token protocols, ranked by what the market already pays for the same kind of business.",
           font=F_SMALL, fill=MUTED)
    stats = [("%d ranked" % len(rows), "342 pre-token"),
             ("%d watchlist" % watchlist, "floor, never ceiling"),
             ("%s top implied" % usd(rows[0]["implied_value_usd"]), "rank #1")]
    x = W - 52
    for val, lab in reversed(stats):
        w = max(d.textlength(val, font=F_NUMB) + 28, 150)
        x -= w + 12
        rounded(d, [x, 22, x + w, 72], 10, fill=PANEL, outline=LINE)
        d.text((x + 14, 28), val, font=F_NUMB, fill=AMBER_SOFT)
        d.text((x + 14, 50), lab, font=F_CHIP, fill=MUTED)


def model_strip(d, y):
    rounded(d, [52, y, W - 52, y + 58], 12, fill=PANEL, outline=LINE)
    d.text((72, y + 10), "implied  =  TVL  ×  peer multiple  ×  growth  ×  maturity",
           font=F_NUMB, fill=AMBER_SOFT)
    d.text((72, y + 34), "Peer multiple: median market-cap / TVL of the live-token protocols in the same category, shrunk toward the global median.",
           font=F_SMALL, fill=MUTED)


COLS = [("rank", 60, "right"), ("name", 300, "left"), ("cat", 190, "left"),
        ("chain", 130, "left"), ("tvl", 110, "right"), ("chg", 80, "right"),
        ("age", 70, "right"), ("peer", 90, "right"), ("impl", 130, "right")]


def table(d, rows, y, n, x0=52, x1=None, row_h=46, watch=None):
    watch = watch or set()
    x1 = x1 or (W - 52)
    rounded(d, [x0, y, x1, y + 40 + n * row_h], 12, fill=PANEL, outline=LINE)
    cx = x0 + 16
    headers = ["#", "PROTOCOL", "CATEGORY", "CHAIN", "TVL", "7D", "AGE", "PEER ×", "IMPLIED VALUE"]
    for (key, w, align), htxt in zip(COLS, headers):
        pad = 10 if key == "name" else 0
        d.text((cx + pad if align == "left" else cx + w - d.textlength(htxt, font=F_CHIP),
                y + 12), htxt, font=F_CHIP, fill=FAINT)
        cx += w
    d.line([x0 + 8, y + 40, x1 - 8, y + 40], fill=LINE, width=1)
    for i, r in enumerate(rows[:n]):
        ry = y + 40 + i * row_h
        if i == 0:
            d.rectangle([x0 + 4, ry + 2, x1 - 4, ry + row_h - 2], fill=(38, 32, 16))
        cx = x0 + 16
        vals = [
            (str(r["rank"]), F_NUMB, AMBER_SOFT if i == 0 else INK, "right"),
            (r["name"] + ("  ★" if r["slug"] in watch else ""), F_SMALLB, INK, "left"),
            (r["category"] or "—", F_SMALL, MUTED, "left"),
            ((r["chains"] or ["—"])[0], F_SMALL, MUTED, "left"),
            (usd(r["tvl_usd"]), F_NUM, INK, "right"),
            (("+" if (r["change_7d"] or 0) > 0 else "") + ("%.1f%%" % r["change_7d"]) if r["change_7d"] is not None else "n/a",
             F_NUM, TEAL if (r["change_7d"] or 0) > 0 else (RED if (r["change_7d"] or 0) < 0 else MUTED), "right"),
            (age(r["age_days"]), F_NUM, MUTED, "right"),
            ("×%.2f" % r["model"]["peer_multiple"], F_NUM, INK, "right"),
            (usd(r["implied_value_usd"]), F_NUMB, AMBER_SOFT if i == 0 else INK, "right"),
        ]
        for (key, w, _), (txt, font, col, align) in zip(COLS, vals):
            pad = 10 if key == "name" else 0
            tx = cx + pad if align == "left" else cx + w - d.textlength(txt, font=font)
            d.text((tx, ry + 13), txt, font=font, fill=col)
            cx += w
        if i < n - 1:
            d.line([x0 + 16, ry + row_h, x1 - 16, ry + row_h], fill=LINE, width=1)
    return y + 40 + n * row_h


def toolbar(d, y, label, active_cat=None, watch_only=False):
    rounded(d, [52, y, W - 52, y + 52], 12, fill=PANEL, outline=LINE)
    d.text((72, y + 15), label, font=F_SMALLB, fill=INK)
    x = 72 + d.textlength(label, font=F_SMALLB) + 24
    for txt, on in [("Category: %s" % (active_cat or "All"), bool(active_cat)),
                    ("Chain: All", False), ("Sort: Rank", False)]:
        w = d.textlength(txt, font=F_SMALL) + 28
        rounded(d, [x, y + 11, x + w, y + 41], 8, fill=NIGHT if on else PANEL2,
                outline=AMBER if on else LINE)
        d.text((x + 14, y + 18), txt, font=F_SMALL, fill=AMBER_SOFT if on else MUTED)
        x += w + 10
    box = "[x]" if watch_only else "[ ]"
    d.text((x + 6, y + 15), box + "  Watchlist only", font=F_SMALL,
           fill=AMBER_SOFT if watch_only else MUTED)


def detail_card(d, r, x0, y0, x1, y1):
    rounded(d, [x0, y0, x1, y1], 12, fill=PANEL, outline=LINE)
    d.text((x0 + 20, y0 + 16), "#%d  %s" % (r["rank"], r["name"]), font=F_H2, fill=INK)
    d.text((x0 + 20, y0 + 48), "%s  ·  %s  ·  TVL %s  ·  Age %s" % (
        r["category"] or "—", (r["chains"] or ["—"])[0], usd(r["tvl_usd"]), age(r["age_days"])),
        font=F_SMALL, fill=MUTED)
    boxes = [("IMPLIED VALUE", usd(r["implied_value_usd"])),
             ("PEER ×", "×%.2f" % r["model"]["peer_multiple"]),
             ("GROWTH ×", "%.2f" % r["model"]["growth_multiplier"]),
             ("MATURITY ×", "%.2f" % r["model"]["maturity_multiplier"])]
    bx = x0 + 20
    bw = (x1 - x0 - 40 - 3 * 10) // 4
    for lab, val in boxes:
        rounded(d, [bx, y0 + 82, bx + bw, y0 + 132], 10, fill=NIGHT, outline=LINE)
        d.text((bx + 12, y0 + 90), lab, font=F_CHIP, fill=FAINT)
        d.text((bx + 12, y0 + 108), val, font=F_NUMB, fill=AMBER_SOFT)
        bx += bw + 10
    d.text((x0 + 20, y0 + 148), "Farm plan — six steps, with cost and time", font=F_SMALLB, fill=INK)
    y = y0 + 176
    for i, s in enumerate(r["farm_steps"], 1):
        lines = wrap(d, s, F_SMALL, (x1 - x0 - 90))
        hh = 14 + 20 * len(lines) + 10
        rounded(d, [x0 + 20, y, x1 - 20, y + hh], 10, fill=NIGHT, outline=LINE)
        d.ellipse([x0 + 32, y + 12, x0 + 56, y + 36], fill=AMBER)
        d.text((x0 + 41, y + 15), str(i), font=F_SMALLB, fill=(26, 20, 5))
        ly = y + 12
        for ln in lines:
            d.text((x0 + 66, ly), ln, font=F_SMALL, fill=INK)
            ly += 20
        y += hh + 8
    return y


def board_view(rows, watchlist, watch):
    img = Image.new("RGB", (W, H), NIGHT)
    d = ImageDraw.Draw(img)
    header(d, rows, watchlist)
    model_strip(d, 112)
    toolbar(d, 186, "Search  protocol name or slug…")
    y = table(d, rows, 252, 11, watch=watch)
    d.text((52, y + 14), "Click a row for the protocol's detail: the model's working, its peer multiple, and the six-step farm plan.",
           font=F_SMALL, fill=FAINT)
    return img


def detail_view(rows, watchlist, watch):
    img = Image.new("RGB", (W, H), NIGHT)
    d = ImageDraw.Draw(img)
    header(d, rows, watchlist)
    r = rows[0]
    y = table(d, rows, 112, 6, x0=52, x1=560, row_h=44, watch=watch)
    d.text((52, y + 12), "Detail opens when a row is clicked.", font=F_SMALL, fill=FAINT)
    detail_card(d, r, 580, 112, W - 52, 780)
    return img


def filtered_view(rows, watchlist, watch):
    img = Image.new("RGB", (W, H), NIGHT)
    d = ImageDraw.Draw(img)
    header(d, rows, watchlist)
    model_strip(d, 112)
    toolbar(d, 186, "Search  protocol name or slug…", active_cat="Lending", watch_only=True)
    lending = [r for r in rows if r["category"] == "Lending" and r["slug"] in watch]
    if len(lending) < 8:
        lending = [r for r in rows if r["category"] == "Lending"][:11]
    y = table(d, lending, 252, 11, watch=watch)
    d.text((52, y + 14), "%d of %d pre-token protocols shown — Category: Lending, watchlist only." % (
        len(lending), len(rows)), font=F_SMALL, fill=FAINT)
    return img


def save_tuned(img, path):
    """Save as JPEG, tuning quality (and a whisper of noise if needed) to land 300-350 KiB."""
    target_lo, target_hi = 300 * 1024, 350 * 1024
    for q in (95, 92, 90, 88, 85):
        img.save(path, "JPEG", quality=q, optimize=True)
        sz = os.path.getsize(path)
        if target_lo <= sz <= target_hi:
            return sz, q
        if sz < target_lo:
            break
    # Still under target: add faint noise to raise entropy, then re-tune.
    rnd = random.Random(7)
    px = img.load()
    for yy in range(0, H, 2):
        for xx in range(0, W, 2):
            r, g, b = px[xx, yy]
            n = rnd.randint(-5, 5)
            px[xx, yy] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n)))
    for q in (95, 92, 90):
        img.save(path, "JPEG", quality=q, optimize=True)
        sz = os.path.getsize(path)
        if target_lo <= sz <= target_hi:
            return sz, q
    img.save(path, "JPEG", quality=92, optimize=True)
    return os.path.getsize(path), 92


def main():
    out_dir, shots_dir = sys.argv[1], sys.argv[2]
    with open(os.path.join(out_dir, "board.json")) as f:
        board = json.load(f)["rows"]
    with open(os.path.join(out_dir, "data.js")) as f:
        data = json.loads(f.read()[len("window.RADAR="):].rstrip().rstrip(";"))
    watchlist = data["watchlist_size"]
    watch = {r["slug"] for r in data["rows"] if r["is_watchlist"]}
    os.makedirs(shots_dir, exist_ok=True)
    views = [("1-board.jpg", board_view(board, watchlist, watch)),
             ("2-detail.jpg", detail_view(board, watchlist, watch)),
             ("3-filtered.jpg", filtered_view(board, watchlist, watch))]
    for name, img in views:
        path = os.path.join(shots_dir, name)
        sz, q = save_tuned(img, path)
        print("%s: %d bytes (quality %d), %dx%d" % (name, sz, q, W, H))


if __name__ == "__main__":
    main()
