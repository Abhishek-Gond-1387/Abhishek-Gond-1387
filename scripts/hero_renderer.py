"""Animated pixel-art workspace hero GIF generator matching Pixel Studio reference."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Sequence

from PIL import Image, ImageDraw

from pixel_font import draw_pixel_text_grid

# Render at 420x240 logical grid scaled 2x -> 840x480!
# Room furniture snaps to 2px blocks (matching crisp 4px pixel art),
# while the monitor terminal renders crisp 1x/2x bitmap text so full commit lines fit!
LOGICAL_W = 420
LOGICAL_H = 240
SCALE = 2
NUM_FRAMES = 60
FRAME_MS = 100

LANG_COLORS = {
    "Python": ((214, 108, 42), (176, 82, 26)),
    "Java": ((58, 128, 186), (40, 96, 146)),
    "HTML": ((214, 72, 52), (170, 50, 34)),
    "Jupyter Notebook": ((236, 198, 66), (160, 74, 178)),
    "JavaScript": ((236, 198, 66), (188, 152, 38)),
    "TypeScript": ((49, 120, 198), (34, 88, 150)),
    "CSS": ((142, 78, 186), (104, 52, 142)),
}

# Crisp 4x6 terminal font for high-legibility full commit lines on the monitor
TERM_4X6 = {
    "A": ["0110", "1001", "1111", "1001", "1001", "0000"],
    "B": ["1110", "1001", "1110", "1001", "1110", "0000"],
    "C": ["0111", "1000", "1000", "1000", "0111", "0000"],
    "D": ["1110", "1001", "1001", "1001", "1110", "0000"],
    "E": ["1111", "1000", "1110", "1000", "1111", "0000"],
    "F": ["1111", "1000", "1110", "1000", "1000", "0000"],
    "G": ["0111", "1000", "1011", "1001", "0111", "0000"],
    "H": ["1001", "1001", "1111", "1001", "1001", "0000"],
    "I": ["1110", "0100", "0100", "0100", "1110", "0000"],
    "J": ["0011", "0001", "0001", "1001", "0110", "0000"],
    "K": ["1001", "1010", "1100", "1010", "1001", "0000"],
    "L": ["1000", "1000", "1000", "1000", "1111", "0000"],
    "M": ["1001", "1111", "1111", "1001", "1001", "0000"],
    "N": ["1001", "1101", "1011", "1001", "1001", "0000"],
    "O": ["0110", "1001", "1001", "1001", "0110", "0000"],
    "P": ["1110", "1001", "1110", "1000", "1000", "0000"],
    "Q": ["0110", "1001", "1001", "1011", "0111", "0000"],
    "R": ["1110", "1001", "1110", "1010", "1001", "0000"],
    "S": ["0111", "1000", "0110", "0001", "1110", "0000"],
    "T": ["1111", "0100", "0100", "0100", "0100", "0000"],
    "U": ["1001", "1001", "1001", "1001", "0110", "0000"],
    "V": ["1001", "1001", "1001", "0110", "0110", "0000"],
    "W": ["1001", "1001", "1111", "1111", "1001", "0000"],
    "X": ["1001", "0110", "0110", "1001", "1001", "0000"],
    "Y": ["1001", "1001", "0110", "0100", "0100", "0000"],
    "Z": ["1111", "0010", "0100", "1000", "1111", "0000"],
    "a": ["0000", "0111", "0001", "0111", "1001", "0111"],
    "b": ["1000", "1110", "1001", "1001", "1110", "0000"],
    "c": ["0000", "0111", "1000", "1000", "0111", "0000"],
    "d": ["0001", "0111", "1001", "1001", "0111", "0000"],
    "e": ["0000", "0110", "1111", "1000", "0111", "0000"],
    "f": ["0011", "0100", "1110", "0100", "0100", "0000"],
    "g": ["0000", "0111", "1001", "0111", "0001", "1110"],
    "h": ["1000", "1110", "1001", "1001", "1001", "0000"],
    "i": ["0100", "0000", "0100", "0100", "0100", "0000"],
    "j": ["0010", "0000", "0010", "0010", "1010", "0100"],
    "k": ["1000", "1010", "1100", "1010", "1001", "0000"],
    "l": ["1100", "0100", "0100", "0100", "0110", "0000"],
    "m": ["0000", "1110", "1111", "1001", "1001", "0000"],
    "n": ["0000", "1110", "1001", "1001", "1001", "0000"],
    "o": ["0000", "0110", "1001", "1001", "0110", "0000"],
    "p": ["0000", "1110", "1001", "1110", "1000", "1000"],
    "q": ["0000", "0111", "1001", "0111", "0001", "0001"],
    "r": ["0000", "1011", "1100", "1000", "1000", "0000"],
    "s": ["0000", "0111", "1100", "0011", "1110", "0000"],
    "t": ["0100", "1110", "0100", "0100", "0011", "0000"],
    "u": ["0000", "1001", "1001", "1001", "0111", "0000"],
    "v": ["0000", "1001", "1001", "0110", "0110", "0000"],
    "w": ["0000", "1001", "1001", "1111", "0110", "0000"],
    "x": ["0000", "1001", "0110", "0110", "1001", "0000"],
    "y": ["0000", "1001", "1001", "0111", "0001", "1110"],
    "z": ["0000", "1111", "0010", "0100", "1111", "0000"],
    "0": ["0110", "1001", "1001", "1001", "0110", "0000"],
    "1": ["0100", "1100", "0100", "0100", "1110", "0000"],
    "2": ["1110", "0001", "0110", "1000", "1111", "0000"],
    "3": ["1110", "0001", "0110", "0001", "1110", "0000"],
    "4": ["1001", "1001", "1111", "0001", "0001", "0000"],
    "5": ["1111", "1000", "1110", "0001", "1110", "0000"],
    "6": ["0111", "1000", "1110", "1001", "0110", "0000"],
    "7": ["1111", "0001", "0010", "0100", "0100", "0000"],
    "8": ["0110", "1001", "0110", "1001", "0110", "0000"],
    "9": ["0110", "1001", "0111", "0001", "1110", "0000"],
    ":": ["0000", "0100", "0000", "0100", "0000", "0000"],
    ".": ["0000", "0000", "0000", "0000", "0100", "0000"],
    ",": ["0000", "0000", "0000", "0100", "1000", "0000"],
    "-": ["0000", "0000", "1110", "0000", "0000", "0000"],
    "_": ["0000", "0000", "0000", "0000", "1111", "0000"],
    "/": ["0001", "0010", "0100", "1000", "0000", "0000"],
    "$": ["0110", "1100", "0110", "0011", "1110", "0000"],
    "(": ["0010", "0100", "0100", "0100", "0010", "0000"],
    ")": ["0100", "0010", "0010", "0010", "0100", "0000"],
    "+": ["0000", "0100", "1110", "0100", "0000", "0000"],
    " ": ["0000", "0000", "0000", "0000", "0000", "0000"],
}


def _draw_term_text(img: Image.Image, text: str, x: int, y: int, color, clip_box: tuple[int, int, int, int]):
    w, h = img.size
    cx = x
    for ch in text:
        rows = TERM_4X6.get(ch, TERM_4X6.get(ch.upper(), TERM_4X6[" "]))
        for ry, row in enumerate(rows):
            py = y + ry
            if py < clip_box[1] or py >= clip_box[3] or py < 0 or py >= h:
                continue
            for rx, bit in enumerate(row):
                if bit == "1":
                    px = cx + rx
                    if clip_box[0] <= px < clip_box[2] and 0 <= px < w:
                        img.putpixel((px, py), color)
        cx += 5


def _blend(base: tuple[int, int, int], overlay: tuple[int, int, int], alpha: float) -> tuple[int, int, int]:
    return (
        int(base[0] * (1.0 - alpha) + overlay[0] * alpha),
        int(base[1] * (1.0 - alpha) + overlay[1] * alpha),
        int(base[2] * (1.0 - alpha) + overlay[2] * alpha),
    )


def _blend_pixel(img: Image.Image, x: int, y: int, overlay: tuple[int, int, int], alpha: float):
    if 0 <= x < LOGICAL_W and 0 <= y < LOGICAL_H:
        img.putpixel((x, y), _blend(img.getpixel((x, y)), overlay, alpha))


def _rounded_mask(w: int, h: int, r: int = 6) -> set[tuple[int, int]]:
    excluded = set()
    corners = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    for cx0, cy0 in corners:
        sx = 1 if cx0 == 0 else -1
        sy = 1 if cy0 == 0 else -1
        for dy in range(r):
            for dx in range(r):
                if (r - 0.5 - dx) ** 2 + (r - 0.5 - dy) ** 2 > r * r:
                    excluded.add((cx0 + sx * dx, cy0 + sy * dy))
    return excluded


def _draw_room_base(img: Image.Image):
    d = ImageDraw.Draw(img)
    # Dark navy striped wallpaper matching reference screenshot
    for x in range(LOGICAL_W):
        stripe = (24, 33, 49) if (x // 12) % 2 == 0 else (28, 38, 56)
        d.line([(x, 0), (x, 181)], fill=stripe)

    # Subtle floor trim
    d.rectangle([0, 180, LOGICAL_W - 1, 183], fill=(38, 49, 68))

    # Warm dark wooden floor planks (y = 184 .. 239)
    plank_colors = [(68, 43, 27), (76, 48, 31), (62, 39, 25), (72, 46, 29)]
    plank_y = [184, 198, 212, 226]
    for idx, py in enumerate(plank_y):
        ph = 14
        d.rectangle([0, py, LOGICAL_W - 1, py + ph - 1], fill=plank_colors[idx])
        d.line([(0, py + ph - 1), (LOGICAL_W - 1, py + ph - 1)], fill=(42, 26, 16))
        d.line([(0, py), (LOGICAL_W - 1, py)], fill=(84, 54, 34))
        offset = (idx * 47 + 28) % 96
        for vx in range(offset, LOGICAL_W, 96):
            d.line([(vx, py), (vx, py + ph - 2)], fill=(46, 29, 18))


def _draw_window_weather(img: Image.Image, frame: int, weather_code: int, is_day: bool):
    d = ImageDraw.Draw(img)
    # Left window matching reference proportions: x=26..118, y=30..124
    d.rectangle([26, 30, 118, 124], fill=(22, 30, 44), outline=(58, 38, 24))
    d.rectangle([28, 32, 116, 122], fill=(32, 44, 62))

    # Sky inside panes
    sky_top = (44, 108, 168) if is_day else (9, 16, 30)
    sky_bot = (92, 162, 214) if is_day else (13, 22, 40)
    for y in range(34, 120):
        t = (y - 34) / 85.0
        d.line([(32, y), (112, y)], fill=_blend(sky_top, sky_bot, t))

    if is_day:
        sun_cx, sun_cy = 92, 52
        for dy in range(-7, 8):
            for dx in range(-7, 8):
                if dx * dx + dy * dy <= 49:
                    c = (255, 224, 102) if dx * dx + dy * dy <= 24 else (245, 190, 68)
                    img.putpixel((sun_cx + dx, sun_cy + dy), c)
    else:
        # Pixelated L-crescent moon in top-right pane matching Screenshot 1
        moon_blocks = [
            (88, 44), (88, 48), (88, 52),
            (92, 52), (96, 52),
        ]
        for bx, by in moon_blocks:
            d.rectangle([bx, by, bx + 3, by + 3], fill=(246, 244, 236))
        # Subtle anti-alias corner pixel like reference moon
        d.rectangle([92, 48, 93, 49], fill=(220, 224, 232))
        d.rectangle([98, 56, 99, 57], fill=(220, 224, 232))

        # Crisp white pixel stars matching Screenshot 1 + gentle twinkle
        stars = [(44, 46, 0), (54, 62, 18), (48, 94, 34), (94, 92, 10), (104, 66, 26)]
        for sx, sy, phase in stars:
            twinkle = 0.5 + 0.5 * (0.5 + 0.5 * math.sin(2 * math.pi * (frame + phase) / NUM_FRAMES))
            c = _blend((12, 20, 36), (242, 246, 255), twinkle)
            d.rectangle([sx, sy, sx + 1, sy + 1], fill=c)

    if weather_code >= 2:
        cloud_col = (195, 215, 235) if is_day else (34, 48, 70)
        shift = int((frame / NUM_FRAMES) * 80)
        for cx0, cy0 in [(34 + (shift % 80), 58), (34 + ((shift + 42) % 80), 96)]:
            for dx in range(14):
                px = 34 + ((cx0 - 34 + dx) % 78)
                h = 3 if 3 <= dx <= 10 else 2
                for dy in range(h):
                    _blend_pixel(img, px, cy0 + dy, cloud_col, 0.55)

    if weather_code >= 51:
        drops = [(38, 36), (48, 48), (62, 38), (80, 52), (98, 40), (44, 84), (86, 88), (106, 82)]
        for dx0, dy0 in drops:
            ry = 34 + ((dy0 - 34 + frame * 3) % 84)
            rx = 34 + ((dx0 - 34 - frame) % 78)
            _blend_pixel(img, rx, ry, (125, 185, 245), 0.85)
            _blend_pixel(img, rx, ry + 1, (90, 150, 215), 0.7)

    # Window crossbars + oak sill
    d.rectangle([69, 32, 74, 121], fill=(38, 44, 56))
    d.rectangle([30, 74, 114, 78], fill=(38, 44, 56))
    d.rectangle([22, 122, 122, 128], fill=(104, 68, 40))
    d.line([(22, 122), (122, 122)], fill=(126, 84, 50))
    d.line([(22, 128), (122, 128)], fill=(60, 38, 22))


def _draw_plant(img: Image.Image, frame: int):
    d = ImageDraw.Draw(img)
    # Terracotta pot resting at y=166..190 (matching Screenshot 1)
    d.rectangle([74, 166, 98, 171], fill=(166, 86, 46))
    d.rectangle([76, 172, 96, 188], fill=(138, 69, 34))
    d.line([(76, 188), (96, 188)], fill=(96, 46, 22))
    d.rectangle([78, 164, 94, 165], fill=(58, 36, 22))

    # Gentle leaf sway (-1..+1 logical px)
    sway = round(math.sin(2 * math.pi * frame / NUM_FRAMES))
    # Stem
    d.rectangle([84, 138, 88, 164], fill=(34, 138, 56))
    # Stepped leaves matching Screenshot 1 silhouette
    leaves = [
        (72 + sway, 150, 83 + sway, 156, (44, 166, 70)),
        (89 + sway, 146, 100 + sway, 152, (44, 166, 70)),
        (72 + sway, 138, 83 + sway, 144, (54, 182, 82)),
        (89 + sway, 134, 100 + sway, 140, (54, 182, 82)),
        (81 + sway, 130, 91 + sway, 136, (66, 196, 94)),
    ]
    for x0, y0, x1, y1, col in leaves:
        d.rectangle([x0, y0, x1, y1], fill=col)


def _draw_signboard(img: Image.Image, name_text: str):
    d = ImageDraw.Draw(img)
    # Centered cream placard matching Screenshot 1: x=130..290, y=20..48
    d.rectangle([131, 22, 291, 50], fill=(16, 22, 34))
    d.rectangle([129, 20, 289, 48], fill=(242, 234, 218), outline=(30, 26, 22))
    # Crisp 2x-scaled 5x7 bitmap text ("ABHISHEK GOND") -> 77*2 = 154px wide
    text_img = Image.new("RGB", (77, 9), (242, 234, 218))
    draw_pixel_text_grid(text_img, name_text, x=0, y=1, color=(30, 26, 22), font="5x7", spacing=1)
    scaled_txt = text_img.resize((154, 18), Image.Resampling.NEAREST)
    img.paste(scaled_txt, (132, 25))


def _draw_clock(img: Image.Image, frame: int, hour: int, minute: int):
    cx, cy = 350, 44
    for dy in range(-18, 19):
        for dx in range(-18, 19):
            dist2 = dx * dx + dy * dy
            if dist2 <= 324:
                col = (28, 24, 22) if dist2 >= 265 else (242, 234, 218)
                img.putpixel((cx + dx, cy + dy), col)
    # Subtle 12/3/6/9 ticks
    for tx, ty in [(cx, cy - 12), (cx + 12, cy), (cx, cy + 12), (cx - 12, cy)]:
        img.putpixel((tx, ty), (156, 146, 132))

    hr_ang = math.radians(((hour % 12) + minute / 60.0) * 30.0 - 90.0)
    min_ang = math.radians(minute * 6.0 - 90.0)
    sec_ang = math.radians((frame / NUM_FRAMES) * 360.0 - 90.0)

    def _hand(ang: float, length: float, col: tuple[int, int, int], width: int = 2):
        steps = int(length * 3)
        for s in range(1, steps + 1):
            r = (s / steps) * length
            px = round(cx + math.cos(ang) * r)
            py = round(cy + math.sin(ang) * r)
            for ox in range(width):
                for oy in range(width):
                    img.putpixel((px + ox, py + oy), col)

    _hand(hr_ang, 8.5, (28, 28, 34), 2)
    _hand(min_ang, 12.5, (28, 28, 34), 2)
    _hand(sec_ang, 13.5, (206, 72, 62), 1)
    img.putpixel((cx, cy), (28, 28, 34))


def _draw_bookshelves(img: Image.Image, languages: Sequence[str]):
    d = ImageDraw.Draw(img)
    # Two clean floating wooden shelves on right wall matching Screenshot 1
    for sy in (110, 148):
        d.rectangle([308, sy, 392, sy + 5], fill=(104, 68, 40))
        d.line([(308, sy), (392, sy)], fill=(124, 82, 50))
        d.line([(308, sy + 5), (392, sy + 5)], fill=(64, 40, 22))

    # Top shelf books packed on the left like Screenshot 1
    langs = list(languages)[:5] if languages else ["Python", "Java", "HTML", "Jupyter Notebook"]
    bx = 310
    specs = [(14, 22), (12, 20), (12, 22), (6, 16), (10, 19)]
    for i, lang in enumerate(langs):
        bw, bh = specs[i % len(specs)]
        if bx + bw > 390:
            break
        col, spine = LANG_COLORS.get(lang, ((110, 140, 175), (82, 108, 138)))
        d.rectangle([bx, 110 - bh, bx + bw - 1, 109], fill=col)
        d.rectangle([bx + bw - 3, 110 - bh, bx + bw - 1, 109], fill=spine)
        d.rectangle([bx + 2, 110 - bh + 4, bx + bw - 4, 110 - bh + 5], fill=(235, 232, 222))
        bx += bw + 2


def _draw_cat(img: Image.Image, frame: int):
    d = ImageDraw.Draw(img)
    # Ginger cat lying on floor below bottom shelf matching Screenshot 1 (x=308..356, y=166..190)
    body = (218, 146, 62)
    hi = (238, 168, 84)
    shade = (174, 110, 42)
    # Torso
    d.rectangle([322, 178, 350, 186], fill=body)
    d.line([(323, 178), (349, 178)], fill=hi)
    # Head
    d.rectangle([344, 170, 355, 180], fill=body)
    d.line([(345, 170), (354, 170)], fill=hi)
    # Ears (subtle twitch)
    ear_dy = -1 if 18 <= frame <= 24 else 0
    d.rectangle([344, 166 + ear_dy, 347, 169], fill=hi)
    d.rectangle([352, 166, 355, 169], fill=hi)
    # Eye blink
    if 46 <= frame <= 49:
        d.line([(348, 175), (350, 175)], fill=shade)
    else:
        d.rectangle([348, 174, 349, 175], fill=(28, 28, 34))
        d.rectangle([352, 174, 353, 175], fill=(28, 28, 34))
    # Paws
    d.rectangle([332, 186, 337, 189], fill=hi)
    d.rectangle([346, 186, 354, 189], fill=hi)
    # Gentle tail wag on left
    wag = round(math.sin(2 * math.pi * frame / 30) * 1.5)
    d.rectangle([310, 182, 321, 185], fill=body)
    d.rectangle([308, 179 + wag, 313, 182 + wag], fill=hi)


def _draw_desk_workspace(img: Image.Image, frame: int, commit_lines: Sequence[str]):
    d = ImageDraw.Draw(img)

    # Warm lamp light cone (subtle breathing glow on wall & desk)
    lamp_alpha = 0.08 + 0.03 * math.sin(2 * math.pi * frame / NUM_FRAMES)
    for ly in range(106, 158):
        half_w = int(10 + (ly - 106) * 0.35)
        for lx in range(148 - half_w, 148 + half_w):
            _blend_pixel(img, lx, ly, (250, 212, 105), lamp_alpha * (1.0 - (ly - 106) / 68.0))

    # Desk legs & desktop matching Screenshot 1
    d.rectangle([140, 164, 146, 190], fill=(78, 50, 30))
    d.rectangle([284, 164, 290, 190], fill=(78, 50, 30))
    d.rectangle([134, 156, 296, 164], fill=(108, 70, 42))
    d.line([(134, 156), (296, 156)], fill=(126, 84, 52))
    d.line([(134, 164), (296, 164)], fill=(70, 44, 26))

    # Desk lamp (left of monitor)
    d.rectangle([140, 152, 154, 155], fill=(60, 66, 76))
    d.rectangle([146, 106, 148, 151], fill=(82, 88, 98))
    d.rectangle([138, 90, 156, 106], fill=(228, 184, 68))
    d.line([(138, 105), (156, 105)], fill=(250, 220, 118))

    # Wide computer monitor (center): x=162..276, y=68..144
    d.rectangle([210, 144, 228, 153], fill=(48, 54, 64))
    d.rectangle([196, 152, 242, 155], fill=(62, 70, 82))
    d.rectangle([162, 68, 276, 144], fill=(44, 50, 60), outline=(28, 33, 40))

    # Monitor dark screen
    d.rectangle([166, 72, 272, 140], fill=(14, 20, 28))

    # Subtle green terminal glow on desk top
    crt_alpha = 0.08 + 0.03 * math.sin(2 * math.pi * frame / NUM_FRAMES + 1.2)
    for gx in range(170, 268):
        _blend_pixel(img, gx, 156, (86, 211, 100), crt_alpha)

    # Terminal prompt header inside screen (fixed)
    clip = (169, 75, 270, 138)
    _draw_term_text(img, "$ git log --oneline", 170, 76, (238, 204, 106), clip)
    if (frame // 10) % 2 == 0:
        d.rectangle([266, 76, 268, 81], fill=(106, 218, 118))
    d.line([(169, 84), (269, 84)], fill=(30, 48, 44))

    # Smooth scrolling full commit lines inside y=[86, 138]
    lines = list(commit_lines) if commit_lines else [
        "Finance: Initial commit",
        "DSV_LAB_EXP: Add numbered exp",
        "Abacus: Require Gemini key",
        "SafarSetu: System design CI",
        "TBO: Update discovery cards",
        "Abacus: Polish minimal chat",
    ]
    line_h = 9
    total_h = len(lines) * line_h
    scroll_px = int((frame / NUM_FRAMES) * total_h)
    scroll_clip = (169, 86, 270, 138)
    for copy in (0, 1):
        for idx, text in enumerate(lines):
            ly = 86 + idx * line_h + copy * total_h - scroll_px
            if ly + 6 < 86 or ly >= 138:
                continue
            col = (146, 224, 152) if idx % 2 == 0 else (188, 232, 198)
            _draw_term_text(img, text[:20], 170, ly, col, scroll_clip)

    # Sleek minimal T-shaped office chair (matching Screenshot 1 so monitor stays visible!)
    d.rectangle([226, 146, 231, 165], fill=(56, 62, 72))
    d.rectangle([206, 164, 236, 169], fill=(56, 62, 72))
    d.rectangle([219, 169, 223, 192], fill=(48, 54, 64))
    d.rectangle([208, 192, 234, 194], fill=(48, 54, 64))

    # Coffee mug + rising steam (right of monitor)
    d.rectangle([258, 144, 269, 155], fill=(238, 232, 224))
    d.rectangle([270, 146, 273, 153], fill=(214, 208, 200))
    d.line([(260, 144), (267, 144)], fill=(96, 62, 40))
    for s_idx in range(3):
        prog = ((frame + s_idx * 20) % 60) / 60.0
        sy = int(141 - prog * 14)
        sx = 263 + round(math.sin(prog * 2 * math.pi + s_idx) * 1.8)
        alpha = (1.0 - prog) * 0.55
        if 124 <= sy <= 142:
            _blend_pixel(img, sx, sy, (226, 232, 240), alpha)


def render_hero_gif(
    out_path: str | Path,
    name_text: str = "ABHISHEK GOND",
    commit_lines: Sequence[str] = (),
    languages: Sequence[str] = (),
    weather_code: int = 3,
    is_day: bool = False,
    hour: int = 18,
    minute: int = 45,
) -> Path:
    """Render and save the animated pixel-art workspace hero GIF."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    corner_mask = _rounded_mask(LOGICAL_W, LOGICAL_H, r=6)

    rgb_frames: list[Image.Image] = []
    for f in range(NUM_FRAMES):
        canvas = Image.new("RGB", (LOGICAL_W, LOGICAL_H))
        _draw_room_base(canvas)
        _draw_window_weather(canvas, f, weather_code=weather_code, is_day=is_day)
        _draw_plant(canvas, f)
        _draw_signboard(canvas, name_text)
        _draw_clock(canvas, f, hour=hour, minute=minute)
        _draw_bookshelves(canvas, languages)
        _draw_cat(canvas, f)
        _draw_desk_workspace(canvas, f, commit_lines)

        for x in range(6, LOGICAL_W - 6):
            canvas.putpixel((x, 0), (35, 43, 54))
            canvas.putpixel((x, LOGICAL_H - 1), (35, 43, 54))
        for y in range(6, LOGICAL_H - 6):
            canvas.putpixel((0, y), (35, 43, 54))
            canvas.putpixel((LOGICAL_W - 1, y), (35, 43, 54))

        rgb_frames.append(canvas)

    sample_strip = Image.new("RGB", (LOGICAL_W, LOGICAL_H * 6))
    for i, idx in enumerate([0, 10, 20, 30, 40, 50]):
        sample_strip.paste(rgb_frames[idx % len(rgb_frames)], (0, i * LOGICAL_H))
    master_q = sample_strip.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = master_q.getpalette() or [0] * (256 * 3)
    global_pal = [0, 0, 0] + pal[: 255 * 3]

    alpha_mask = Image.new("L", (LOGICAL_W, LOGICAL_H), 255)
    for lx, ly in corner_mask:
        alpha_mask.putpixel((lx, ly), 0)
    alpha_scaled = alpha_mask.resize((LOGICAL_W * SCALE, LOGICAL_H * SCALE), Image.Resampling.NEAREST)
    alp_bytes = alpha_scaled.tobytes()

    frames: list[Image.Image] = []
    for canvas in rgb_frames:
        q_small = canvas.quantize(palette=master_q, dither=Image.Dither.NONE)
        q_scaled = q_small.resize((LOGICAL_W * SCALE, LOGICAL_H * SCALE), Image.Resampling.NEAREST)
        remapped = Image.new("P", q_scaled.size)
        remapped.putpalette(global_pal)
        src_bytes = q_scaled.tobytes()
        remapped.frombytes(bytes(0 if a < 128 else min(255, b + 1) for b, a in zip(src_bytes, alp_bytes)))
        remapped.info["transparency"] = 0
        frames.append(remapped)

    frames[0].save(
        out_path,
        save_all=True,
        append_images=frames[1:],
        duration=FRAME_MS,
        loop=0,
        optimize=True,
        transparency=0,
    )
    return out_path
