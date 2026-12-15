"""Draws the live game image: who is X, who is O, who played each cell and in which order."""
import io

from PIL import Image, ImageDraw, ImageFont

from game import LINES, BOT_ID

W, H, CELL, GAP, TOP = 720, 960, 200, 14, 230
BG, PANEL, CELL_BG, MUTED, TEXT = (18, 20, 33), (30, 34, 54), (40, 45, 70), (130, 138, 170), (240, 242, 255)
RED, GREEN, GOLD = (255, 82, 99), (60, 214, 140), (255, 205, 80)


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:               # very old Pillow
        return ImageFont.load_default()


def label(name, fallback):
    """The built-in font only has Latin letters, so other scripts fall back to Player 1 / Player 2."""
    name = (name or "").strip()
    return name[:14] if name and name.isascii() and name.isprintable() else fallback


def initial(name, fallback):
    return label(name, fallback)[:1].upper()


def center(draw, xy, text, f, fill):
    x, y = xy
    box = draw.textbbox((0, 0), text, font=f)
    draw.text((x - (box[0] + box[2]) / 2, y - (box[1] + box[3]) / 2), text, font=f, fill=fill)


def cell_box(i):
    r, c = divmod(i, 3)
    x = 46 + c * (CELL + GAP)
    y = TOP + r * (CELL + GAP)
    return x, y, x + CELL, y + CELL


def render(game) -> bytes:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    names = {s: label(game.p[s]["name"] if game.p[s]["id"] != BOT_ID else "Axiom Bot", f"Player {n}")
             for n, s in enumerate("XO", 1)}
    names["O"] = names["O"] if game.ready else "Waiting..."

    center(d, (W / 2, 55), "TIC  TAC  TOE", font(52), TEXT)
    for s, x, col in (("X", 30, RED), ("O", W // 2 + 10, GREEN)):
        d.rounded_rectangle((x, 105, x + 320, 190), 22, fill=PANEL, outline=col, width=3)
        center(d, (x + 48, 147), s, font(56), col)
        d.text((x + 95, 120), names[s], font=font(34), fill=TEXT)
        d.text((x + 95, 163), f"wins {game.p[s]['wins']}", font=font(20), fill=MUTED)

    order = {cell: n for n, (cell, _) in enumerate(game.moves, 1)}
    who = {cell: s for cell, s in game.moves}
    for i in range(9):
        x0, y0, x1, y1 = cell_box(i)
        win = i in game.line
        d.rounded_rectangle((x0, y0, x1, y1), 28, fill=CELL_BG, outline=GOLD if win else None, width=6 if win else 0)
        cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, who.get(i)
        if s == "X":
            for a, b in (((-52, -52), (52, 52)), ((-52, 52), (52, -52))):
                d.line((cx + a[0], cy + a[1], cx + b[0], cy + b[1]), fill=RED, width=22)
        elif s == "O":
            d.ellipse((cx - 56, cy - 56, cx + 56, cy + 56), outline=GREEN, width=20)
        if s:
            d.text((x0 + 16, y0 + 10), f"#{order[i]}", font=font(24), fill=MUTED)
            fb = "1" if s == "X" else "2"
            d.text((x1 - 38, y1 - 44), initial(game.p[s]["name"] if game.p[s]["id"] != BOT_ID else "Axiom Bot", fb),
                   font=font(28), fill=RED if s == "X" else GREEN)
        else:
            d.text((x1 - 34, y1 - 40), str(i + 1), font=font(22), fill=(70, 76, 108))

    if game.line:
        (a, b), colour = (game.line[0], game.line[2]), GOLD
        (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = cell_box(a), cell_box(b)
        d.line(((ax0 + ax1) / 2, (ay0 + ay1) / 2, (bx0 + bx1) / 2, (by0 + by1) / 2), fill=colour, width=14)

    if game.winner:
        text, col = f"{names[game.winner]} wins!", GOLD
    elif game.over:
        text, col = "It's a draw", MUTED
    elif not game.ready:
        text, col = "Waiting for Player 2", MUTED
    else:
        text, col = f"{names[game.turn]}'s turn ({game.turn})", RED if game.turn == "X" else GREEN
    center(d, (W / 2, 880), text, font(40), col)
    if game.moves:
        cell, s = game.moves[-1]
        center(d, (W / 2, 925), f"last: {names[s]} played {s} on cell {cell + 1}", font(24), MUTED)

    out = io.BytesIO()
    img.save(out, "PNG", optimize=True)
    return out.getvalue()
