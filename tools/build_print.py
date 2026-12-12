# -*- coding: utf-8 -*-
"""Build the CMYK print PDFs (folded card + DL envelope) and their artwork.

All artwork is generated locally and deterministically:
  * 300 dpi DeviceCMYK JPEG backgrounds (full bleed)
  * vector text drawn with embedded Noto Sans SC TTF subsets
  * TrimBox / BleedBox / CropBox written after the PDF is closed
"""

from __future__ import annotations

import io
import math
import os
import sys
from pathlib import Path

import pikepdf
from PIL import Image, ImageDraw
from reportlab.lib.colors import CMYKColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "invite"))
import design

FONT_REG = str(ROOT / "assets" / "fonts" / "NotoSansSC-Regular.ttf")
FONT_BOLD = str(ROOT / "assets" / "fonts" / "NotoSansSC-Bold.ttf")
BG_DIR = ROOT / "print" / "bg"
OUT_CARD = ROOT / "print" / "card.pdf"
OUT_ENV = ROOT / "print" / "envelope.pdf"

U = mm  # 1 mm in points
DPI = 300

CARD_W, CARD_H = 303, 216       # page with 3 mm bleed
CARD_TRIM_W, CARD_TRIM_H = 297, 210
ENV_W, ENV_H = 226, 116
ENV_TRIM_W, ENV_TRIM_H = 220, 110
TRIM = 3
FOLD = 151.5                    # 297 / 2

NAVY = CMYKColor(*design.CMYK_NAVY)
NAVY_DEEP = CMYKColor(*design.CMYK_NAVY_DEEP)
CREAM = CMYKColor(*design.CMYK_CREAM)
CORAL = CMYKColor(*design.CMYK_CORAL)
INK = CMYKColor(*design.CMYK_INK)
CREAM_LIGHT_C = CMYKColor(0.03, 0.04, 0.10, 0.01)

# CMYK 0..255 equivalents used by Pillow artwork
P_NAVY = (217, 166, 89, 153)
P_NAVY_DEEP = (230, 184, 115, 184)
P_CREAM = (10, 15, 36, 5)
P_CREAM_LIGHT = (8, 10, 26, 3)
P_CORAL = (0, 184, 204, 5)


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(4))


def px(mm_val):
    return int(round(mm_val * DPI / 25.4))


def cmyk_gradient(w, h, top, bottom):
    img = Image.new("CMYK", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        d.line([(0, y), (w, y)], fill=mix(top, bottom, y / max(1, h - 1)))
    return img


def cring(d, cx, cy, r, width, color):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=max(1, width))


def make_card_outer():
    w, h = px(CARD_W), px(CARD_H)
    img = cmyk_gradient(w, h, P_NAVY, P_NAVY_DEEP)
    d = ImageDraw.Draw(img)
    # hero portal on the front cover (right half), in page pixel coordinates
    cx, cy = px(252), px(150)
    for r_mm, wid, col in ((62, 0.9, mix(P_NAVY, P_CREAM, 0.10)),
                           (48, 0.5, mix(P_NAVY, P_CREAM, 0.17)),
                           (34, 2.4, mix(P_NAVY, P_CREAM, 0.10)),
                           (22, 0.5, mix(P_NAVY, P_CREAM, 0.17))):
        cring(d, cx, cy, px(r_mm), max(1, int(px(wid))),
              tuple(int(v) for v in col))
    d.arc([cx - px(48), cy - px(48), cx + px(48), cy + px(48)],
          start=205, end=320, fill=P_CORAL, width=max(2, int(px(1.5))))
    d.ellipse([cx + px(46), cy - px(6), cx + px(52), cy], fill=P_CORAL)
    # dot matrix on the back cover
    for i in range(6):
        for j in range(5):
            x = px(22 + i * 4.2)
            y = px(164 + j * 4.2)
            d.ellipse([x, y, x + px(1.0), y + px(1.0)],
                      fill=mix(P_NAVY, P_CREAM, 0.22))
    # large ghost numerals on the back cover
    # (drawn as vector text on top of the artwork in the PDF, not here)
    img.save(BG_DIR / "card-outer.jpg", "JPEG", quality=95, dpi=(DPI, DPI),
             subsampling=0)
    return img


def make_card_inner():
    w, h = px(CARD_W), px(CARD_H)
    img = cmyk_gradient(w, h, P_CREAM_LIGHT, P_CREAM)
    d = ImageDraw.Draw(img)
    # very faint portal echo, tucked under the QR block so the agenda stays clean
    cx, cy = px(285), px(45)
    for r_mm, wid, t in ((38, 0.5, 0.055), (28, 1.6, 0.045), (18, 0.5, 0.07)):
        cring(d, cx, cy, px(r_mm), max(1, int(px(wid))),
              mix(P_CREAM, P_NAVY, t))
    img.save(BG_DIR / "card-inner.jpg", "JPEG", quality=95, dpi=(DPI, DPI),
             subsampling=0)
    return img


def make_envelope():
    w, h = px(ENV_W), px(ENV_H)
    img = cmyk_gradient(w, h, P_CREAM_LIGHT, P_CREAM)
    d = ImageDraw.Draw(img)
    cx, cy = px(232), px(18)
    for r_mm, wid, t in ((58, 0.7, 0.10), (44, 0.5, 0.14), (30, 2.0, 0.09)):
        cring(d, cx, cy, px(r_mm), max(1, int(px(wid))),
              mix(P_CREAM, P_NAVY, t))
    d.arc([cx - px(58), cy - px(58), cx + px(58), cy + px(58)],
          start=150, end=260, fill=mix(P_CORAL, P_CREAM, 0.40),
          width=max(1, int(px(1.0))))
    # thin rule inside the trim area
    d.rectangle([px(8), px(8), px(ENV_W - 8), px(8.35)],
                fill=mix(P_CREAM, P_NAVY, 0.12))
    img.save(BG_DIR / "envelope.jpg", "JPEG", quality=95, dpi=(DPI, DPI),
             subsampling=0)
    return img


# ---------------------------------------------------------------- text helpers
def register_fonts():
    pdfmetrics.registerFont(TTFont("NotoSC", FONT_REG))
    pdfmetrics.registerFont(TTFont("NotoSCB", FONT_BOLD))


def text_width_pt(s, size, bold=False):
    return pdfmetrics.stringWidth(s, "NotoSCB" if bold else "NotoSC", size)


def draw_text(c, x, y, s, size, color, tracking=0.0, bold=False, anchor="left"):
    font = "NotoSCB" if bold else "NotoSC"
    c.setFont(font, size)
    c.setFillColor(color)
    widths = [pdfmetrics.stringWidth(ch, font, size) for ch in s]
    total = sum(widths) + tracking * size * max(0, len(s) - 1)
    xp = x * U
    if anchor == "right":
        xp -= total
    elif anchor == "center":
        xp -= total / 2
    for ch, w in zip(s, widths):
        c.drawString(xp, y * U, ch)
        xp += w + tracking * size


def wrap_text(s, size, max_width_mm, bold=False):
    max_pt = max_width_mm * U
    font = "NotoSCB" if bold else "NotoSC"
    lines, cur = [], ""
    for ch in s:
        if pdfmetrics.stringWidth(cur + ch, font, size) <= max_pt or not cur:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def rule(c, x0, y, x1, color, weight=0.8):
    c.setStrokeColor(color)
    c.setLineWidth(weight)
    c.line(x0 * U, y * U, x1 * U, y * U)


def dashed_box(c, x, y, w, h, color, weight=0.6, dash=(2, 2)):
    c.setStrokeColor(color)
    c.setLineWidth(weight)
    c.setDash(dash)
    c.rect(x * U, y * U, w * U, h * U, stroke=1, fill=0)
    c.setDash()


def blank_lines(c, x0, x1, y0, count, step, color):
    c.setStrokeColor(color)
    c.setLineWidth(0.35)
    for i in range(count):
        y = y0 - i * step
        c.line(x0 * U, y * U, x1 * U, y * U)


# ---------------------------------------------------------------- pages
def card_outer(c):
    c.drawImage(str(BG_DIR / "card-outer.jpg"), 0, 0,
                width=CARD_W * U, height=CARD_H * U,
                preserveAspectRatio=False)
    # back cover
    c.setStrokeColor(CREAM)
    c.setLineWidth(1.1)
    c.circle(18 * U, 190 * U, 3.2 * U, stroke=1, fill=0)
    c.setFillColor(CORAL)
    c.circle(18 * U, 190 * U, 0.65 * U, stroke=0, fill=1)
    draw_text(c, 24, 189, "会员空间平台", 9, CREAM, tracking=0.10)
    draw_text(c, 18, 24, "OPEN DAY", 7, CREAM, tracking=0.24)
    draw_text(c, 18, 18, "INVITATION · 2026", 6.5,
              CMYKColor(0.04, 0.06, 0.14, 0.80), tracking=0.18)
    # hero front cover
    draw_text(c, 166, 190, "INVITATION · 2026", 7.5,
              CMYKColor(0.04, 0.06, 0.14, 0.80), tracking=0.18)
    draw_text(c, 166, 172, "会员空间平台", 13, CREAM, tracking=0.12)
    rule(c, 166, 166, 196, CORAL, 1.4)
    draw_text(c, 166, 138, "上线开放日", 46, CREAM, tracking=0.01, bold=True)
    draw_text(c, 166, 120, "OPEN DAY", 18, CORAL, tracking=0.26, bold=True)
    draw_text(c, 166, 108, "从场地运营，到产业资源连接", 9.5,
              CMYKColor(0.04, 0.06, 0.14, 0.52), tracking=0.02)
    rule(c, 166, 103, 250, CMYKColor(0.04, 0.06, 0.14, 0.40), 0.4)
    draw_text(c, 166, 82, "2026 年 12 月 20 日 14:00", 11.5, CREAM,
              tracking=0.02)
    draw_text(c, 166, 73, "示例城市 · 示例场地（占位）", 8.5,
              CMYKColor(0.04, 0.06, 0.14, 0.58), tracking=0.02)
    draw_text(c, 166, 26, "凭邀请函入场 · 预留席位", 7,
              CMYKColor(0.04, 0.06, 0.14, 0.55), tracking=0.06)
    draw_text(c, 300, 26, "OPEN DAY 2026", 7,
              CMYKColor(0.04, 0.06, 0.14, 0.55), tracking=0.16, anchor="right")


def card_inner(c):
    c.drawImage(str(BG_DIR / "card-inner.jpg"), 0, 0,
                width=CARD_W * U, height=CARD_H * U,
                preserveAspectRatio=False)
    # left page: greeting
    draw_text(c, 20, 188, "INVITATION / 邀请函", 7, INK, tracking=0.14)
    rule(c, 20, 184, 48, CORAL, 1.2)
    draw_text(c, 20, 172, "尊敬的嘉宾：", 10.5, NAVY, bold=True)
    body = (
        "您好。会员空间平台将在 2026 年 12 月 20 日 14:00，于示例城市 · "
        "示例场地（占位）举办上线开放日。"
        "第一期建设成果将首次完整呈现：会员数据中台、知识库与 SOP 工作台、"
        "资源对接与商机流转、招商工作台、会员端与官网，以及一组 AI 辅助工具。"
        "我们期待与您一起，把场地运营升级为产业资源连接。敬请光临。"
    )
    # keep explicit paragraph breaks so the typography reads like a letter
    paras = [
        "您好。会员空间平台将在 2026 年 12 月 20 日 14:00，于示例城市 · "
        "示例场地（占位）举办上线开放日。",
        "第一期建设成果将首次完整呈现：会员数据中台、知识库与 SOP 工作台、"
        "资源对接与商机流转、招商工作台、会员端与官网，以及一组 AI 辅助工具。",
        "我们期待与您一起，把场地运营升级为产业资源连接。敬请光临。",
    ]
    y = 158
    for para in paras:
        for ln in wrap_text(para, 8.6, 112):
            draw_text(c, 20, y, ln, 8.6, CMYKColor(0.00, 0.00, 0.00, 0.88))
            y -= 5.0
        y -= 2.0
    draw_text(c, 20, 38, "会员空间平台运营团队", 9.5, NAVY, bold=True)
    draw_text(c, 20, 31, "2026 年 12 月", 8, CMYKColor(0.00, 0.00, 0.00, 0.62))
    # right page: agenda
    draw_text(c, 171, 188, "AGENDA / 议程", 9, CORAL, tracking=0.16)
    rule(c, 171, 184, 200, CORAL, 1.2)
    items = [
        ("14:00", "签到与空间导览", "领取会员手册，参观共享办公与洽谈区"),
        ("14:30", "平台发布", "会员数据中台、资源对接与商机流转首发"),
        ("15:10", "主题分享", "从场地运营到产业资源连接"),
        ("15:50", "自由洽谈", "会员企业一对一资源对接"),
        ("16:30", "冷餐交流", "预留席位，凭邀请函入场"),
    ]
    yy = 173
    for i, (t, title, desc) in enumerate(items):
        draw_text(c, 171, yy, t, 7.2, CORAL, tracking=0.02, bold=True)
        draw_text(c, 184, yy, title, 10, NAVY, tracking=0.01, bold=True)
        draw_text(c, 184, yy - 5.2, desc, 7.0, CMYKColor(0.00, 0.00, 0.00, 0.60))
        yy -= 19.5
    # registration block
    rule(c, 171, 67, 244, CMYKColor(0.00, 0.00, 0.00, 0.25), 0.4)
    draw_text(c, 171, 59, "扫码报名 · 预留席位", 9, NAVY, bold=True,
              tracking=0.02)
    draw_text(c, 171, 51, "报名截止 12 月 18 日", 7,
              CMYKColor(0.00, 0.00, 0.00, 0.62))
    draw_text(c, 171, 45, "凭邀请函入场", 7,
              CMYKColor(0.00, 0.00, 0.00, 0.62))
    # QR placeholder
    c.setFillColor(CREAM_LIGHT_C)
    c.setStrokeColor(NAVY)
    c.setLineWidth(0.5)
    c.roundRect(250 * U, 45 * U, 30 * U, 30 * U, 2 * U, stroke=1, fill=1)
    # decorative non-scannable modules
    c.setFillColor(NAVY)
    step = 30 / 25
    for row in range(25):
        for col in range(25):
            h = ((row * 25 + col * 13 + row * 7) % 5)
            if h in (0, 1):
                if 8 <= row <= 16 and 3 <= col <= 21:
                    continue
                c.rect((252 + col * step) * U, (47 + (24 - row) * step) * U,
                       step * U * 0.92, step * U * 0.92, stroke=0, fill=1)
    c.setFillColor(CREAM_LIGHT_C)
    c.rect(257 * U, 56 * U, 16 * U, 5 * U, stroke=1, fill=1)
    c.setFillColor(NAVY)
    c.setFont("NotoSC", 5.2)
    c.drawCentredString(265 * U, 57.4 * U, "DEMO")
    draw_text(c, 265, 42, "报名二维码占位", 6,
              CMYKColor(0.00, 0.00, 0.00, 0.62), anchor="center")


def envelope(c):
    c.drawImage(str(BG_DIR / "envelope.jpg"), 0, 0,
                width=ENV_W * U, height=ENV_H * U,
                preserveAspectRatio=False)
    # logo / placeholder text mark
    c.setStrokeColor(NAVY)
    c.setLineWidth(0.9)
    c.circle(18 * U, 96 * U, 3.0 * U, stroke=1, fill=0)
    c.setFillColor(CORAL)
    c.circle(18 * U, 96 * U, 0.6 * U, stroke=0, fill=1)
    draw_text(c, 24, 95, "会员空间平台", 9, NAVY, tracking=0.10)
    draw_text(c, 24, 88, "OPEN DAY · 2026", 6, CMYKColor(0.00, 0.00, 0.00, 0.60),
              tracking=0.16)
    rule(c, 18, 82, 46, CORAL, 1.0)
    # recipient placeholder frame
    c.setStrokeColor(NAVY)
    c.setLineWidth(0.6)
    c.roundRect(92 * U, 44 * U, 100 * U, 44 * U, 2 * U, stroke=1, fill=0)
    draw_text(c, 96, 82, "收件人（占位）", 6.5, CMYKColor(0.00, 0.00, 0.00, 0.55))
    blank_lines(c, 98, 186, 73, 3, 9, CMYKColor(0.00, 0.00, 0.00, 0.30))
    # stamp placeholder
    dashed_box(c, 204, 91, 15, 18, NAVY, 0.5)
    draw_text(c, 211.5, 99, "邮票位", 4.8, CMYKColor(0.00, 0.00, 0.00, 0.55),
              anchor="center")
    # sender placeholder
    draw_text(c, 18, 30, "寄件人（占位）", 6.5,
              CMYKColor(0.00, 0.00, 0.00, 0.55))
    blank_lines(c, 18, 70, 25, 2, 5.5, CMYKColor(0.00, 0.00, 0.00, 0.30))
    draw_text(c, 18, 14, "本信封为演示样例，地址与人物均为虚构。", 5,
              CMYKColor(0.00, 0.00, 0.00, 0.50))
    draw_text(c, 220, 14, "OPEN DAY 2026", 5.5,
              CMYKColor(0.00, 0.00, 0.00, 0.50), tracking=0.14, anchor="right")


def set_boxes(path, trim_w, trim_h):
    with pikepdf.open(path, allow_overwriting_input=True) as pdf:
        for page in pdf.pages:
            mb = [float(v) for v in page.MediaBox]
            page.MediaBox = mb
            page.BleedBox = mb
            page.CropBox = mb
            page.TrimBox = [TRIM * U, TRIM * U,
                            (TRIM + trim_w) * U, (TRIM + trim_h) * U]
        pdf.save(path)


def build():
    BG_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT / "print").mkdir(parents=True, exist_ok=True)
    make_card_outer()
    make_card_inner()
    make_envelope()
    register_fonts()

    c = canvas.Canvas(str(OUT_CARD), pagesize=(CARD_W * U, CARD_H * U),
                      initialFontName="NotoSC", enforceColorSpace="cmyk",
                      pageCompression=1)
    c.setTitle("会员空间平台 · 上线开放日 / 对折卡")
    card_outer(c)
    c.showPage()
    card_inner(c)
    c.showPage()
    c.save()
    set_boxes(OUT_CARD, CARD_TRIM_W, CARD_TRIM_H)

    c = canvas.Canvas(str(OUT_ENV), pagesize=(ENV_W * U, ENV_H * U),
                      initialFontName="NotoSC", enforceColorSpace="cmyk",
                      pageCompression=1)
    c.setTitle("会员空间平台 · 上线开放日 / DL 信封")
    envelope(c)
    c.showPage()
    c.save()
    set_boxes(OUT_ENV, ENV_TRIM_W, ENV_TRIM_H)
    print("built", OUT_CARD, OUT_CARD.stat().st_size, "bytes")
    print("built", OUT_ENV, OUT_ENV.stat().st_size, "bytes")


if __name__ == "__main__":
    build()