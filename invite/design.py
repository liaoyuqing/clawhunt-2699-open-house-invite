# -*- coding: utf-8 -*-
"""Shared design system for the OPEN DAY invitation.

One source of truth for palette, copy, layout geometry and the name/company
auto-fit rules. invite/build_invites.py renders PNGs from this module and
invite/export_svg.py serialises the same geometry to editable SVG.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT_REGULAR = ROOT / "assets" / "fonts" / "NotoSansSC-Regular.ttf"
FONT_BOLD = ROOT / "assets" / "fonts" / "NotoSansSC-Bold.ttf"

# ---------------------------------------------------------------- palette
NAVY = (31, 42, 68)          # #1F2A44
NAVY_DEEP = (18, 25, 42)
NAVY_SOFT = (44, 58, 87)
CREAM = (232, 220, 200)      # #E8DCC8
CREAM_LIGHT = (246, 240, 228)
CORAL = (228, 87, 46)        # #E4572E
INK = (24, 28, 38)
WHITE = (255, 255, 255)

# Print CMYK tokens (0..1) matched by proof to the sRGB tokens above.
CMYK_NAVY = (0.85, 0.65, 0.35, 0.60)
CMYK_NAVY_DEEP = (0.90, 0.72, 0.45, 0.72)
CMYK_CREAM = (0.04, 0.06, 0.14, 0.02)
CMYK_CORAL = (0.00, 0.72, 0.80, 0.02)
CMYK_INK = (0.00, 0.00, 0.00, 1.00)

# ---------------------------------------------------------------- copy
BRAND_MARK = "会员空间平台"
EVENT_CN = "上线开放日"
EVENT_EN = "OPEN DAY"
EVENT_FULL = "会员空间平台 · 上线开放日"
DATE_CN = "2026 年 12 月 20 日 14:00"
VENUE_CN = "示例城市 · 示例场地（占位）"
TAGLINE = "从场地运营，到产业资源连接"

AGENDA = [
    ("14:00", "签到与空间导览", "领取会员手册，参观共享办公与洽谈区"),
    ("14:30", "平台发布", "会员数据中台、资源对接与商机流转首发"),
    ("15:10", "主题分享", "从场地运营到产业资源连接"),
    ("15:50", "自由洽谈", "会员企业一对一资源对接"),
    ("16:30", "冷餐交流", "预留席位，凭邀请函入场"),
]

REG_TITLE = "扫码报名 · 预留席位"
REG_SUB = "报名截止 12 月 18 日 · 凭邀请函入场"
REG_NOTE = "席位有限，敬请回复确认"
FOOTER_CN = "本邀请函为演示样例，人物与企业均为虚构。"
FOOTER_EN = "OPEN DAY 2026"
QR_LABEL = "报名二维码占位"
GUEST_LABEL = "致 · INVITED GUEST"
FICTIONAL_TAG = "（虚构）演示"

# ---------------------------------------------------------------- fit rules
NAME_BOX = 460
NAME_SIZES = (96, 88, 80, 72)
NAME_TRACKING = 0.02
COMPANY_BOX = 560
COMPANY_SIZES = (48, 44, 40, 36)
COMPANY_TRACKING = 0.01

CANVAS_W = 1080
CANVAS_H = 1920
LONG_H = 3200
OUT_SCALE = 2


def _font(size: float, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else FONT_REGULAR
    return ImageFont.truetype(str(path), max(1, int(round(size))))


def text_width(text: str, size: float, tracking: float = 0.0,
               bold: bool = False) -> float:
    """Typographic advance width in design pixels (1x)."""
    font = _font(size, bold)
    if not text:
        return 0.0
    char_sum = sum(font.getlength(ch) for ch in text)
    return char_sum + tracking * size * max(0, len(text) - 1)


def ink_bbox_width(text: str, size: float, tracking: float = 0.0,
                   bold: bool = False) -> float:
    """Measured ink extent (first glyph left bearing .. last glyph right edge)."""
    font = _font(size, bold)
    if not text:
        return 0.0
    widths = [font.getlength(ch) for ch in text]
    left = font.getbbox(text[0])[0]
    prefix = sum(widths[:-1]) + tracking * size * (len(text) - 1)
    last = text[-1]
    right = prefix + font.getbbox(last)[2]
    return max(0.0, right - left)


def fit_name(name: str) -> dict:
    """Apply the documented name auto-fit rule.

    width = size * chars + 0.02 * size * (chars - 1); pick first size <= 460.
    At 72 px a 2-line wrap is the last resort; never shrink below 72.
    """
    chars = len(name)
    for size in NAME_SIZES:
        width = text_width(name, size, NAME_TRACKING, bold=True)
        if width <= NAME_BOX + 1e-6:
            return {
                "name_chars": chars,
                "name_font_size": size,
                "bbox_width": round(width, 2),
                "box_width": NAME_BOX,
                "overflow": False,
                "wrap": False,
                "name_lines": [name],
            }
    cut = math.ceil(chars / 2)
    lines = [name[:cut], name[cut:]] if chars > 1 else [name]
    widths = [text_width(line, NAME_SIZES[-1], NAME_TRACKING, bold=True)
              for line in lines]
    return {
        "name_chars": chars,
        "name_font_size": NAME_SIZES[-1],
        "bbox_width": round(max(widths), 2),
        "box_width": NAME_BOX,
        "overflow": max(widths) > NAME_BOX,
        "wrap": True,
        "name_lines": lines,
    }


def fit_company(company: str) -> dict:
    for size in COMPANY_SIZES:
        width = text_width(company, size, COMPANY_TRACKING)
        if width <= COMPANY_BOX + 1e-6:
            return {
                "company_chars": len(company),
                "company_font_size": size,
                "company_width": round(width, 2),
                "company_box_width": COMPANY_BOX,
                "truncated": False,
                "company_display": company,
            }
    size = COMPANY_SIZES[-1]
    display = company
    while len(display) > 4:
        display = display[:-1]
        cand = display + "…"
        if text_width(cand, size, COMPANY_TRACKING) <= COMPANY_BOX:
            display = cand
            break
    width = text_width(display, size, COMPANY_TRACKING)
    return {
        "company_chars": len(company),
        "company_font_size": size,
        "company_width": round(width, 2),
        "company_box_width": COMPANY_BOX,
        "truncated": True,
        "company_display": display,
    }


# ---------------------------------------------------------------- primitives
def _c(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def vertical_gradient(w: int, h: int, top, bottom) -> Image.Image:
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=_c(top, bottom, t))
    return img


def draw_tracked(d: ImageDraw.ImageDraw, xy, text: str, size: float, fill,
                 rs: float, tracking: float = 0.0, bold: bool = False,
                 baseline: bool = True, right: float | None = None):
    """Draw text with letter-spacing, coordinates in design px."""
    font = _font(size * rs, bold)
    total = (sum(font.getlength(ch) for ch in text)
             + tracking * size * rs * max(0, len(text) - 1))
    x = xy[0] * rs
    if right is not None:
        x = right * rs - total
    y = xy[1] * rs
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill, anchor="ls" if baseline else "lt")
        x += font.getlength(ch) + tracking * size * rs
    return total / rs


def centered_text(d, cx, baseline_y, text, size, fill, rs, tracking=0.0,
                  bold=False):
    w = text_width(text, size, tracking, bold) * rs
    x = cx * rs - w / 2
    font = _font(size * rs, bold)
    for ch in text:
        d.text((x, baseline_y * rs), ch, font=font, fill=fill, anchor="ls")
        x += font.getlength(ch) + tracking * size * rs


def ring(d, cx, cy, r, width, color, rs):
    box = [(cx - r) * rs, (cy - r) * rs, (cx + r) * rs, (cy + r) * rs]
    d.ellipse(box, outline=color, width=max(1, int(width * rs)))


def block(d, x0, y0, x1, y1, color, rs, radius=0):
    box = [x0 * rs, y0 * rs, x1 * rs, y1 * rs]
    if radius:
        d.rounded_rectangle(box, radius=radius * rs, fill=color)
    else:
        d.rectangle(box, fill=color)


def hline(d, x0, x1, y, color, rs, width=1):
    d.rectangle([x0 * rs, y * rs, x1 * rs, (y + width) * rs], fill=color)


def vline(d, x, y0, y1, color, rs, width=1):
    d.rectangle([x * rs, y0 * rs, (x + width) * rs, y1 * rs], fill=color)


def diamond(d, cx, cy, rx, ry, fill, rs, outline=None, width=0):
    pts = [(cx * rs, (cy - ry) * rs), ((cx + rx) * rs, cy * rs),
           (cx * rs, (cy + ry) * rs), ((cx - rx) * rs, cy * rs)]
    d.polygon(pts, fill=fill, outline=outline, width=max(1, int(width * rs)))


def qr_placeholder(d, x, y, size, rs, dark=NAVY, light=WHITE, label_font=18):
    """Deterministic decorative QR-like block. Not a real, scannable code."""
    block(d, x, y, x + size, y + size, light, rs, radius=8)
    pad = size * 0.09
    inner = size - 2 * pad
    modules = 25
    m = inner / modules
    seed = hashlib.sha256(b"member-space-open-day-demo-qr").digest()
    for row in range(modules):
        for col in range(modules):
            v = seed[(row * modules + col) % len(seed)] ^ (row * 7 + col * 13)
            if v % 5 in (0, 1):
                d.rectangle([(x + pad + col * m) * rs, (y + pad + row * m) * rs,
                             (x + pad + (col + 1) * m) * rs,
                             (y + pad + (row + 1) * m) * rs], fill=dark)
    for fx, fy in ((0, 0), (modules - 7, 0), (0, modules - 7)):
        bx = x + pad + fx * m
        by = y + pad + fy * m
        d.rectangle([bx * rs, by * rs, (bx + 7 * m) * rs, (by + 7 * m) * rs],
                    fill=light)
        d.rectangle([bx * rs, by * rs, (bx + 7 * m) * rs, (by + 7 * m) * rs],
                    outline=dark, width=max(1, int(1.2 * rs)))
        d.rectangle([(bx + m) * rs, (by + m) * rs,
                     (bx + 6 * m) * rs, (by + 6 * m) * rs], fill=dark)
        d.rectangle([(bx + 2 * m) * rs, (by + 2 * m) * rs,
                     (bx + 5 * m) * rs, (by + 5 * m) * rs], fill=light)
        d.rectangle([(bx + 3 * m) * rs, (by + 3 * m) * rs,
                     (bx + 4 * m) * rs, (by + 4 * m) * rs], fill=dark)
    lw = size * 0.86
    lh = 30
    lx = x + (size - lw) / 2
    ly = y + size * 0.5 - lh / 2
    block(d, lx, ly, lx + lw, ly + lh, light, rs, radius=6)
    d.rectangle([lx * rs, ly * rs, (lx + lw) * rs, (ly + lh) * rs],
                outline=dark, width=max(1, int(1 * rs)))
    centered_text(d, x + size / 2, ly + 20, "DEMO", label_font,
                  dark, rs, tracking=0.20)


# ---------------------------------------------------------------- hero art
def draw_hero(d, cx, cy, rs, size=1.0):
    soft = _c(NAVY, CREAM, 0.16)
    faint = _c(NAVY, CREAM, 0.09)
    ring(d, cx, cy, 292 * size, 2.2, faint, rs)
    ring(d, cx, cy, 246 * size, 1.4, soft, rs)
    ring(d, cx, cy, 196 * size, 8.0, _c(NAVY, CREAM, 0.10), rs)
    ring(d, cx, cy, 132 * size, 1.4, soft, rs)
    ring(d, cx, cy, 82 * size, 2.2, faint, rs)
    d.arc([(cx - 246 * size) * rs, (cy - 246 * size) * rs,
           (cx + 246 * size) * rs, (cy + 246 * size) * rs],
          start=208, end=322, fill=CORAL, width=max(2, int(4 * rs)))
    d.ellipse([(cx - 132 * size) * rs, (cy - 132 * size) * rs,
               (cx + 132 * size) * rs, (cy + 132 * size) * rs],
              fill=_c(NAVY, CREAM, 0.055))
    d.ellipse([(cx + 238 * size) * rs, (cy - 26 * size) * rs,
               (cx + 258 * size) * rs, (cy - 6 * size) * rs], fill=CORAL)
    for i in range(5):
        for j in range(4):
            px = cx - 300 * size + i * 18 * size
            py = cy + 150 * size + j * 18 * size
            d.ellipse([px * rs, py * rs, (px + 3.2) * rs, (py + 3.2) * rs],
                      fill=_c(NAVY, CREAM, 0.28))


def draw_header(d, rs):
    ring(d, 86, 92, 20, 2, CREAM, rs)
    d.ellipse([84 * rs, 90 * rs, 88 * rs, 94 * rs], fill=CORAL)
    draw_tracked(d, (118, 100), BRAND_MARK, 26, _c(NAVY, CREAM, 0.92), rs,
                 tracking=0.14)
    draw_tracked(d, (1002, 100), "INVITATION · 2026", 17,
                 _c(NAVY, CREAM, 0.46), rs, tracking=0.16, right=1002)


def draw_date_block(d, rs, y=664):
    vline(d, 72, y - 4, y + 88, CORAL, rs, width=3)
    draw_tracked(d, (96, y + 28), DATE_CN, 31, CREAM, rs, tracking=0.02)
    draw_tracked(d, (96, y + 68), VENUE_CN, 24, _c(NAVY, CREAM, 0.64), rs,
                 tracking=0.02)


def draw_vertical_hero(d, rs):
    draw_header(d, rs)
    draw_tracked(d, (72, 236), "OPEN DAY / 邀请函", 26,
                 _c(NAVY, CREAM, 0.82), rs, tracking=0.08)
    hline(d, 72, 136, 262, CORAL, rs, width=3)
    draw_tracked(d, (70, 396), EVENT_CN, 112, CREAM, rs, tracking=0.01,
                 bold=True)
    draw_tracked(d, (74, 462), EVENT_EN, 38, CORAL, rs, tracking=0.28,
                 bold=True)
    draw_tracked(d, (74, 520), TAGLINE, 27, _c(NAVY, CREAM, 0.68), rs,
                 tracking=0.04)
    hline(d, 72, 566, 568, _c(NAVY, CREAM, 0.22), rs, width=1)
    draw_date_block(d, rs, 630)


def draw_guest_panel(d, guest, rs, y=1290, h=280):
    block(d, 62, y, 1018, y + h, CREAM, rs, radius=22)
    block(d, 62, y, 68, y + h, CORAL, rs)
    cx, cy, r = 902, y + 142, 72
    ring(d, cx, cy, r, 1.4, _c(CREAM, NAVY, 0.55), rs)
    ring(d, cx, cy, r - 7, 0.8, _c(CREAM, NAVY, 0.28), rs)
    centered_text(d, cx, cy - 2, "OPEN", 12, _c(CREAM, NAVY, 0.55), rs,
                  tracking=0.14)
    centered_text(d, cx, cy + 16, "DAY", 12, _c(CREAM, NAVY, 0.55), rs,
                  tracking=0.14)
    centered_text(d, cx, cy + 38, "2026", 11, _c(CREAM, NAVY, 0.40), rs,
                  tracking=0.10)
    draw_tracked(d, (990, y + 34), FICTIONAL_TAG, 15,
                 _c(CREAM, NAVY, 0.45), rs, tracking=0.04, right=990)
    draw_tracked(d, (110, y + 48), GUEST_LABEL, 16, _c(CREAM, NAVY, 0.50), rs,
                 tracking=0.12)
    fit = fit_name(guest["display_name"])
    if fit["wrap"]:
        for i, line in enumerate(fit["name_lines"]):
            draw_tracked(d, (110, y + 120 + i * 74), line,
                         fit["name_font_size"], NAVY, rs, tracking=NAME_TRACKING,
                         bold=True)
    else:
        draw_tracked(d, (110, y + 150), guest["display_name"],
                     fit["name_font_size"], NAVY, rs, tracking=NAME_TRACKING,
                     bold=True)
    hline(d, 110, 156, y + 172, CORAL, rs, width=3)
    fitc = fit_company(guest["company"])
    draw_tracked(d, (110, y + 226), fitc["company_display"],
                 fitc["company_font_size"], _c(CREAM, NAVY, 0.85), rs,
                 tracking=COMPANY_TRACKING)


def draw_agenda(d, rs, x=72, start_y=846, row=104, items=None, number_size=17,
                title_size=33, desc_size=21):
    items = items if items is not None else AGENDA[:4]
    draw_tracked(d, (x, start_y - 28), "AGENDA / 议程", 19, CORAL, rs,
                 tracking=0.18)
    for i, (time, title, desc) in enumerate(items):
        yy = start_y + i * row
        draw_tracked(d, (x, yy + 8), f"{i + 1:02d}", number_size,
                     _c(NAVY, CREAM, 0.46), rs, tracking=0.08, bold=True)
        vline(d, x + 44, yy - 12, yy + 46, _c(NAVY, CREAM, 0.24), rs, width=1)
        draw_tracked(d, (x + 64, yy + 6), title, title_size, CREAM, rs,
                     tracking=0.02, bold=True)
        draw_tracked(d, (x + 64, yy + 42), desc, desc_size,
                     _c(NAVY, CREAM, 0.64), rs, tracking=0.02)


def draw_qr_block(d, rs, x=792, y=1622, size=204):
    qr_placeholder(d, x, y, size, rs, dark=NAVY, light=CREAM_LIGHT)
    draw_tracked(d, (x + size / 2, y + size + 22), QR_LABEL, 14,
                 _c(NAVY, CREAM, 0.56), rs, tracking=0.04)


def draw_vertical_registration(d, rs):
    draw_tracked(d, (72, 1676), REG_TITLE, 34, CREAM, rs, tracking=0.02,
                 bold=True)
    draw_tracked(d, (72, 1716), REG_SUB, 21, _c(NAVY, CREAM, 0.64), rs,
                 tracking=0.02)
    draw_tracked(d, (72, 1752), REG_NOTE, 21, _c(NAVY, CREAM, 0.64), rs,
                 tracking=0.02)
    draw_qr_block(d, rs)


def draw_footer(d, rs, y=1884):
    draw_tracked(d, (72, y), FOOTER_CN, 14, _c(NAVY, CREAM, 0.42), rs,
                 tracking=0.02)
    draw_tracked(d, (1008, y), FOOTER_EN, 14, _c(NAVY, CREAM, 0.42), rs,
                 tracking=0.14, right=1008)


def draw_vertical(d, rs, guest):
    draw_hero(d, 930, 330, rs, size=0.92)
    draw_vertical_hero(d, rs)
    draw_agenda(d, rs)
    draw_guest_panel(d, guest, rs)
    draw_vertical_registration(d, rs)
    draw_footer(d, rs)

# ---------------------------------------------------------------- long form
def wrap_by_width(text: str, size: float, max_width: float, tracking=0.02):
    lines = []
    cur = ""
    for ch in text:
        cand = cur + ch
        if text_width(cand, size, tracking) <= max_width or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def draw_timeline(d, rs):
    draw_tracked(d, (72, 812), "AGENDA / 议程时间轴", 20, CORAL, rs,
                 tracking=0.16)
    hline(d, 72, 1008, 832, _c(NAVY, CREAM, 0.16), rs, width=1)
    vline(d, 150, 884, 2236, _c(NAVY, CREAM, 0.26), rs, width=2)
    row = 260
    for i, (time, title, desc) in enumerate(AGENDA):
        yy = 900 + i * row
        draw_tracked(d, (72, yy + 22), time, 24, CORAL, rs, tracking=0.06,
                     bold=True)
        d.ellipse([(144) * rs, (yy + 10) * rs, (156) * rs, (yy + 22) * rs],
                  fill=CORAL)
        draw_tracked(d, (204, yy + 22), title, 38, CREAM, rs,
                     tracking=0.02, bold=True)
        lines = wrap_by_width(desc, 23, 760, 0.02)
        for j, line in enumerate(lines):
            draw_tracked(d, (204, yy + 66 + j * 34), line, 23,
                         _c(NAVY, CREAM, 0.64), rs, tracking=0.02)
    # closing quote
    hline(d, 72, 120, 2300, CORAL, rs, width=4)
    draw_tracked(d, (72, 2360), TAGLINE, 42, CREAM, rs, tracking=0.02,
                 bold=True)
    draw_tracked(d, (72, 2404), "OPEN DAY · 2026 · INVITATION", 18,
                 _c(NAVY, CREAM, 0.44), rs, tracking=0.16)


def draw_long_registration(d, rs):
    draw_tracked(d, (72, 2862), REG_TITLE, 34, CREAM, rs, tracking=0.02,
                 bold=True)
    draw_tracked(d, (72, 2904), REG_SUB, 21, _c(NAVY, CREAM, 0.64), rs,
                 tracking=0.02)
    draw_tracked(d, (72, 2940), REG_NOTE, 21, _c(NAVY, CREAM, 0.64), rs,
                 tracking=0.02)
    qr_placeholder(d, 792, 2812, 190, rs, dark=NAVY, light=CREAM_LIGHT)
    draw_tracked(d, (792 + 95, 2812 + 190 + 22), QR_LABEL, 14,
                 _c(NAVY, CREAM, 0.56), rs, tracking=0.04)


def draw_long(d, rs, guest):
    draw_hero(d, 940, 390, rs, size=1.0)
    draw_vertical_hero(d, rs)
    draw_timeline(d, rs)
    draw_guest_panel(d, guest, rs, y=2480, h=280)
    draw_long_registration(d, rs)
    draw_footer(d, rs, y=3150)
