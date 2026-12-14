"""Animated pixel-art workspace hero GIF generator for GitHub Profile README."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Sequence

from PIL import Image, ImageDraw

from pixel_font import draw_pixel_text_grid

LOGICAL_W = 210
LOGICAL_H = 120
SCALE = 4
NUM_FRAMES = 60
FRAME_MS = 100

LANG_COLORS = {
    "Python": ((53, 114, 165), (255, 212, 59)),
    "JavaScript": ((225, 195, 58), (180, 148, 32)),
    "TypeScript": ((49, 120, 198), (34, 88, 150)),
    "Java": ((208, 102, 42), (160, 72, 24)),
    "HTML": ((227, 76, 38), (178, 52, 24)),
    "Jupyter Notebook": ((218, 91, 11), (165, 65, 8)),
    "CSS": ((111, 66, 193), (82, 48, 150)),
    "PLpgSQL": ((51, 103, 145), (36, 76, 110)),
    "Shell": ((137, 224, 81), (95, 175, 50)),
    "Dockerfile": ((56, 77, 84), (39, 55, 61)),
}


def _blend(base: tuple[int, int, int], overlay: tuple[int, int, int], alpha: float) -> tuple[int, int, int]:
    return (
        int(base[0] * (1.0 - alpha) + overlay[0] * alpha),
        int(base[1] * (1.0 - alpha) + overlay[1] * alpha),
        int(base[2] * (1.0 - alpha) + overlay[2] * alpha),
    )


def _blend_pixel(img: Image.Image, x: int, y: int, overlay: tuple[int, int, int], alpha: float):
    if 0 <= x < LOGICAL_W and 0 <= y < LOGICAL_H:
        img.putpixel((x, y), _blend(img.getpixel((x, y)), overlay, alpha))


def _rounded_mask(w: int, h: int, r: int = 3) -> set[tuple[int, int]]:
    """Return coordinates outside a rounded rectangle in logical pixels."""
    excluded = set()
    corners = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    for cx0, cy0 in corners:
        sx = 1 if cx0 == 0 else -1
        sy = 1 if cy0 == 0 else -1
        for dy in range(r):
            for dx in range(r):
                if dx + dy < r:
                    excluded.add((cx0 + sx * dx, cy0 + sy * dy))
    return excluded


def _draw_room_base(img: Image.Image):
    d = ImageDraw.Draw(img)
    # Vertical striped wallpaper
    for x in range(LOGICAL_W):
        stripe = (22, 32, 46) if (x // 6) % 2 == 0 else (26, 37, 53)
        d.line([(x, 0), (x, 90)], fill=stripe)

    # Baseboard
    d.rectangle([0, 89, LOGICAL_W - 1, 91], fill=(34, 46, 62))
    d.line([(0, 89), (LOGICAL_W - 1, 89)], fill=(45, 60, 80))

    # Wooden floor planks
    plank_colors = [(67, 42, 26), (76, 48, 30), (60, 38, 24), (71, 45, 28)]
    plank_y = [92, 99, 106, 113]
    for idx, py in enumerate(plank_y):
        ph = 6 if idx < 3 else 7
        d.rectangle([0, py, LOGICAL_W - 1, py + ph - 1], fill=plank_colors[idx])
        d.line([(0, py + ph - 1), (LOGICAL_W - 1, py + ph - 1)], fill=(40, 24, 15))
        # Staggered vertical plank seams
        offset = (idx * 23 + 17) % 48
        for vx in range(offset, LOGICAL_W, 48):
            d.line([(vx, py), (vx, py + ph - 2)], fill=(45, 28, 17))
            if vx + 2 < LOGICAL_W:
                d.point((vx + 2, py + 2), fill=(86, 55, 35))


def _draw_window_weather(img: Image.Image, frame: int, weather_code: int, is_day: bool):
    d = ImageDraw.Draw(img)
    # Outer window frame
    d.rectangle([16, 16, 56, 62], fill=(82, 52, 32), outline=(52, 32, 18))
    # Sky backdrop
    sky_top = (44, 108, 168) if is_day else (9, 15, 28)
    sky_bot = (92, 162, 214) if is_day else (15, 24, 42)
    for y in range(19, 59):
        t = (y - 19) / 39.0
        col = _blend(sky_top, sky_bot, t)
        d.line([(19, y), (53, y)], fill=col)

    # Celestial bodies
    if is_day:
        # Warm pixel sun
        sun_cx, sun_cy = 44, 27
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                if dx * dx + dy * dy <= 10:
                    c = (255, 224, 102) if dx * dx + dy * dy <= 5 else (245, 190, 68)
                    img.putpixel((sun_cx + dx, sun_cy + dy), c)
    else:
        # Pixelated crescent moon (matching reference screenshot!)
        moon_pixels = [
            (43, 23), (44, 23),
            (42, 24), (43, 24),
            (42, 25), (43, 25),
            (42, 26), (43, 26), (44, 26), (45, 26),
            (43, 27), (44, 27), (45, 27),
        ]
        for mx, my in moon_pixels:
            img.putpixel((mx, my), (242, 238, 224))
        # Twinkling stars
        stars = [(24, 24, 0), (29, 31, 15), (49, 33, 30), (23, 45, 45), (44, 49, 20), (31, 53, 38)]
        for sx, sy, phase in stars:
            twinkle = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(2 * math.pi * (frame + phase) / NUM_FRAMES))
            _blend_pixel(img, sx, sy, (220, 235, 255), twinkle)

    # Drifting clouds when cloudy/overcast/foggy/rainy (weather_code >= 2)
    if weather_code >= 2:
        cloud_col = (195, 215, 235) if is_day else (42, 58, 82)
        cloud_hi = (228, 240, 250) if is_day else (58, 78, 108)
        shift1 = int((frame / NUM_FRAMES) * 35)
        clouds = [(19 + ((shift1) % 35), 29), (19 + ((shift1 + 18) % 35), 46)]
        for cx, cy in clouds:
            for dx, dy, col in [
                (0, 1, cloud_col), (1, 0, cloud_hi), (2, 0, cloud_hi), (3, 0, cloud_hi),
                (4, 1, cloud_col), (1, 1, cloud_col), (2, 1, cloud_col), (3, 1, cloud_col),
                (5, 1, cloud_col),
            ]:
                px = 19 + ((cx - 19 + dx) % 35)
                if 19 <= px <= 53 and 19 <= cy + dy <= 58:
                    _blend_pixel(img, px, cy + dy, col, 0.72)

    # Falling rain when weather_code >= 51
    if weather_code >= 51:
        drops = [(22, 20), (28, 26), (34, 21), (41, 28), (48, 22), (25, 40), (39, 44), (50, 41)]
        for dx0, dy0 in drops:
            ry = 19 + ((dy0 - 19 + frame * 2) % 39)
            rx = 19 + ((dx0 - 19 - (frame // 2)) % 35)
            _blend_pixel(img, rx, ry, (125, 185, 245), 0.85)
            if ry + 1 <= 58:
                _blend_pixel(img, rx, ry + 1, (90, 150, 215), 0.65)

    # Window cross mullions & sill (drawn on top of sky)
    d.rectangle([35, 18, 37, 59], fill=(82, 52, 32))
    d.rectangle([18, 37, 54, 39], fill=(82, 52, 32))
    d.rectangle([13, 62, 59, 65], fill=(104, 67, 41))
    d.line([(13, 62), (59, 62)], fill=(122, 80, 50))
    d.line([(13, 65), (59, 65)], fill=(58, 36, 21))

    # Subtle ambient window glow on wall below sill
    glow_col = (120, 175, 225) if is_day else (65, 95, 145)
    for gy in range(66, 74):
        alpha = 0.08 * (1.0 - (gy - 66) / 8.0)
        for gx in range(18, 55):
            _blend_pixel(img, gx, gy, glow_col, alpha)


def _draw_plant(img: Image.Image, frame: int):
    d = ImageDraw.Draw(img)
    # Terracotta pot
    d.rectangle([31, 84, 43, 86], fill=(158, 82, 44))
    d.rectangle([32, 87, 42, 94], fill=(130, 65, 33))
    d.line([(32, 94), (42, 94)], fill=(88, 43, 21))
    d.rectangle([33, 83, 41, 83], fill=(56, 36, 22))

    # Gentle swaying leaf offset (-1, 0, +1)
    sway = round(math.sin(2 * math.pi * frame / NUM_FRAMES))
    # Main stem
    d.rectangle([36, 70, 38, 83], fill=(35, 134, 54))
    # Leaves (left/right tiers)
    leaves = [
        (30 + sway, 72, 35 + sway, 74, (46, 160, 67)),
        (39 + sway, 69, 44 + sway, 71, (63, 185, 80)),
        (29 + sway, 77, 35 + sway, 79, (46, 160, 67)),
        (39 + sway, 75, 45 + sway, 77, (35, 134, 54)),
        (35 + sway, 67, 39 + sway, 69, (63, 185, 80)),
    ]
    for x0, y0, x1, y1, col in leaves:
        d.rectangle([x0, y0, x1, y1], fill=col)


def _draw_signboard(img: Image.Image, name_text: str):
    d = ImageDraw.Draw(img)
    # Banner drop shadow
    d.rectangle([63, 11, 149, 25], fill=(14, 20, 30))
    # Banner frame & cream placard
    d.rectangle([61, 9, 147, 23], fill=(242, 233, 216), outline=(30, 24, 20))
    d.line([(62, 10), (146, 10)], fill=(252, 246, 234))
    # Centered 5x7 pixel text ("ABHISHEK GOND" -> 77px wide)
    draw_pixel_text_grid(img, name_text, x=66, y=13, color=(26, 28, 34), font="5x7", spacing=1)


def _draw_clock(img: Image.Image, frame: int, hour: int, minute: int):
    cx, cy = 175, 21
    # Pixel circle r=9
    for dy in range(-9, 10):
        for dx in range(-9, 10):
            dist2 = dx * dx + dy * dy
            if dist2 <= 85:
                col = (30, 24, 20) if dist2 >= 66 else (242, 233, 216)
                img.putpixel((cx + dx, cy + dy), col)
    # 12/3/6/9 ticks
    for tx, ty in [(cx, cy - 6), (cx + 6, cy), (cx, cy + 6), (cx - 6, cy)]:
        img.putpixel((tx, ty), (150, 140, 126))

    # Hour & minute hands (fixed to real IST time + tiny subtle movement)
    hr_ang = math.radians(((hour % 12) + minute / 60.0) * 30.0 - 90.0)
    min_ang = math.radians(minute * 6.0 - 90.0)
    sec_ang = math.radians((frame / NUM_FRAMES) * 360.0 - 90.0)

    def _draw_hand(ang: float, length: float, color: tuple[int, int, int]):
        steps = int(length * 3)
        for s in range(1, steps + 1):
            r = (s / steps) * length
            px = round(cx + math.cos(ang) * r)
            py = round(cy + math.sin(ang) * r)
            img.putpixel((px, py), color)

    _draw_hand(hr_ang, 4.2, (28, 30, 36))
    _draw_hand(min_ang, 6.2, (28, 30, 36))
    _draw_hand(sec_ang, 6.6, (215, 78, 68))
    img.putpixel((cx, cy), (28, 30, 36))


def _draw_bookshelves(img: Image.Image, languages: Sequence[str]):
    d = ImageDraw.Draw(img)
    # Top & bottom shelves
    for sy in (55, 75):
        d.rectangle([154, sy, 196, sy + 2], fill=(104, 67, 41))
        d.line([(154, sy), (196, sy)], fill=(122, 80, 50))
        d.rectangle([158, sy + 3, 160, sy + 4], fill=(68, 42, 24))
        d.rectangle([190, sy + 3, 192, sy + 4], fill=(68, 42, 24))

    # Top shelf books (one per language!)
    langs = list(languages)[:7] if languages else ["Python", "JavaScript", "TypeScript", "Java", "HTML"]
    bx = 156
    heights = [11, 10, 12, 9, 11, 10, 9]
    widths = [5, 4, 5, 4, 4, 4, 4]
    for i, lang in enumerate(langs):
        bw = widths[i % len(widths)]
        bh = heights[i % len(heights)]
        if bx + bw > 195:
            break
        col, spine = LANG_COLORS.get(lang, ((110, 140, 175), (82, 108, 138)))
        d.rectangle([bx, 55 - bh, bx + bw - 1, 54], fill=col)
        d.line([(bx + bw - 1, 55 - bh), (bx + bw - 1, 54)], fill=spine)
        d.line([(bx + 1, 55 - bh + 2), (bx + bw - 2, 55 - bh + 2)], fill=(235, 235, 225))
        bx += bw + 1

    # Bottom shelf: 2 small reference notebooks + mini retro gadget
    d.rectangle([157, 67, 161, 74], fill=(48, 115, 86))
    d.rectangle([162, 69, 165, 74], fill=(182, 128, 46))
    # Mini dark cube with green LED
    d.rectangle([182, 68, 189, 74], fill=(38, 45, 56), outline=(24, 29, 36))
    d.point((187, 72), fill=(63, 185, 80))


def _draw_cat(img: Image.Image, frame: int):
    d = ImageDraw.Draw(img)
    # Ginger cat lounging near bottom right (x=154..176, y=83..95)
    body = (224, 142, 58)
    hi = (242, 168, 86)
    shade = (184, 108, 38)
    # Sleeping/resting torso
    d.rectangle([159, 89, 173, 94], fill=body)
    d.line([(160, 89), (172, 89)], fill=hi)
    # Tabby stripes
    d.line([(163, 90), (163, 92)], fill=shade)
    d.line([(167, 90), (167, 92)], fill=shade)
    # Head
    d.rectangle([170, 84, 176, 90], fill=body)
    d.line([(171, 84), (175, 84)], fill=hi)
    # Ears (subtle twitch on frames 20..24)
    ear_dy = -1 if 20 <= frame <= 24 else 0
    d.rectangle([170, 82 + ear_dy, 171, 83], fill=hi)
    d.rectangle([175, 82, 176, 83], fill=hi)
    # Eyes (blink on frames 45..48)
    if 45 <= frame <= 48:
        d.line([(172, 87), (172, 87)], fill=shade)
        d.line([(174, 87), (174, 87)], fill=shade)
    else:
        img.putpixel((172, 87), (26, 28, 34))
        img.putpixel((174, 87), (26, 28, 34))
    # Paws
    d.rectangle([168, 93, 175, 94], fill=hi)
    # Wagging tail (on left of body)
    tail_wave = round(math.sin(2 * math.pi * frame / 30))
    d.rectangle([154, 92, 158, 93], fill=body)
    d.rectangle([152, 90 + tail_wave, 154, 92 + max(0, tail_wave)], fill=hi)


def _draw_desk_workspace(img: Image.Image, frame: int, commit_lines: Sequence[str]):
    d = ImageDraw.Draw(img)

    # Desk shadow on floor
    d.rectangle([68, 95, 152, 97], fill=(44, 27, 16))

    # Desk legs & desktop
    d.rectangle([70, 81, 73, 95], fill=(74, 46, 26))
    d.rectangle([147, 81, 150, 95], fill=(74, 46, 26))
    d.rectangle([66, 76, 154, 80], fill=(108, 70, 42))
    d.line([(66, 76), (154, 76)], fill=(128, 84, 52))
    d.line([(66, 80), (154, 80)], fill=(72, 45, 26))

    # Warm lamp light cone (animated subtle breathing glow)
    lamp_alpha = 0.09 + 0.04 * math.sin(2 * math.pi * frame / NUM_FRAMES)
    for ly in range(53, 76):
        spread = int((ly - 52) * 0.42)
        for lx in range(66 - spread // 2, 78 + spread):
            _blend_pixel(img, lx, ly, (250, 210, 95), lamp_alpha * (1.0 - (ly - 53) / 32.0))

    # Desk lamp
    d.rectangle([69, 73, 75, 75], fill=(56, 62, 72))
    d.line([(72, 53), (72, 72)], fill=(76, 82, 94))
    d.polygon([(68, 45), (76, 45), (78, 53), (66, 53)], fill=(232, 184, 58))
    d.line([(67, 52), (77, 52)], fill=(252, 224, 120))

    # Monitor stand & bezel
    d.rectangle([104, 69, 114, 75], fill=(46, 52, 62))
    d.rectangle([98, 74, 120, 75], fill=(58, 66, 78))
    d.rectangle([74, 31, 141, 69], fill=(44, 51, 61), outline=(28, 33, 40))

    # Monitor screen
    d.rectangle([76, 33, 139, 67], fill=(11, 18, 26))

    # Subtle monitor CRT glow on desk
    crt_alpha = 0.08 + 0.03 * math.sin(2 * math.pi * frame / NUM_FRAMES + 1.0)
    for gx in range(79, 136):
        _blend_pixel(img, gx, 76, (86, 211, 100), crt_alpha)

    # Fixed terminal prompt header inside screen
    draw_pixel_text_grid(img, "$ git log", 78, 35, (86, 211, 100), font="3x5", spacing=1)
    # Blinking cursor block
    if (frame // 10) % 2 == 0:
        d.rectangle([116, 35, 118, 39], fill=(86, 211, 100))
    d.line([(77, 41), (138, 41)], fill=(28, 46, 42))

    # Smooth scrolling commits inside clip region y=[43, 66]
    lines = list(commit_lines) if commit_lines else [
        "FINANCE: INIT",
        "ABACUS: GEMINI",
        "DSV_LAB: EXP10",
        "SAFARSETU: API",
        "TBO: DISCOVERY",
    ]
    line_h = 7
    total_h = len(lines) * line_h
    scroll_px = int((frame / NUM_FRAMES) * total_h)
    clip = (77, 43, 139, 66)
    for copy in (0, 1):
        for idx, text in enumerate(lines):
            ly = 43 + idx * line_h + copy * total_h - scroll_px
            if ly + 5 < 43 or ly >= 66:
                continue
            col = (182, 232, 192) if idx % 2 == 0 else (126, 206, 146)
            draw_pixel_text_grid(img, text[:15], 78, ly, col, font="3x5", spacing=1, clip_box=clip)

    # Desk keyboard & mouse pad right in front of monitor
    d.rectangle([89, 74, 117, 75], fill=(32, 37, 45))
    for kx in range(90, 116, 2):
        img.putpixel((kx, 74), (66, 74, 88))
    d.rectangle([121, 74, 125, 75], fill=(42, 48, 58))

    # Office chair silhouette (center-front of desk, tucked low so screen stays clear)
    d.rectangle([115, 81, 117, 94], fill=(42, 48, 56))
    d.rectangle([107, 79, 125, 81], fill=(54, 61, 71))
    d.rectangle([109, 67, 123, 78], fill=(44, 50, 59), outline=(30, 35, 42))
    d.line([(106, 94), (126, 94)], fill=(42, 48, 56))

    # Coffee mug + rising steam
    d.rectangle([140, 70, 145, 75], fill=(235, 229, 220))
    d.rectangle([146, 71, 147, 74], fill=(210, 204, 195))
    d.line([(141, 70), (144, 70)], fill=(96, 62, 40))
    # Steam particles
    for s_idx in range(3):
        prog = ((frame + s_idx * 20) % 60) / 60.0
        sy = int(68 - prog * 8)
        sx = 142 + round(math.sin(prog * 2 * math.pi + s_idx) * 1.1)
        alpha = (1.0 - prog) * 0.55
        if 58 <= sy <= 69:
            _blend_pixel(img, sx, sy, (225, 232, 240), alpha)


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
    corner_mask = _rounded_mask(LOGICAL_W, LOGICAL_H, r=3)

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

        # Crisp 1px rounded card border on logical canvas
        for x in range(3, LOGICAL_W - 3):
            canvas.putpixel((x, 0), (35, 43, 54))
            canvas.putpixel((x, LOGICAL_W * 0 + LOGICAL_H - 1), (35, 43, 54))
        for y in range(3, LOGICAL_H - 3):
            canvas.putpixel((0, y), (35, 43, 54))
            canvas.putpixel((LOGICAL_W - 1, y), (35, 43, 54))
        for cx, cy in [(1, 2), (2, 1), (LOGICAL_W - 2, 2), (LOGICAL_W - 3, 1), (1, LOGICAL_H - 3), (2, LOGICAL_H - 2), (LOGICAL_W - 2, LOGICAL_H - 3), (LOGICAL_W - 3, LOGICAL_H - 2)]:
            canvas.putpixel((cx, cy), (35, 43, 54))

        rgb_frames.append(canvas)

    # Build a shared 255-color palette from sample frames so frames don't flicker
    sample_strip = Image.new("RGB", (LOGICAL_W, LOGICAL_H * 6))
    for i, idx in enumerate([0, 10, 20, 30, 40, 50]):
        sample_strip.paste(rgb_frames[idx % len(rgb_frames)], (0, i * LOGICAL_H))
    master_q = sample_strip.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = master_q.getpalette() or [0] * (256 * 3)
    global_pal = [0, 0, 0] + pal[: 255 * 3]

    # Build precomputed logical corner mask scaled 4x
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
