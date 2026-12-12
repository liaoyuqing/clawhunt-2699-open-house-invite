# -*- coding: utf-8 -*-
"""Serialise the print layouts to editable, true-millimetre SVG.

The PDFs in this folder are the production files (DeviceCMYK, 300 dpi,
3 mm bleed).  These SVGs are the editable design sources at trim size:
they use RGB tokens, live vector type and named fold guides, and are not
intended to replace the PDF for output.
"""

from __future__ import annotations

import hashlib
import html
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "print"

NAVY = "#1F2A44"
NAVY_DEEP = "#12192A"
CREAM = "#E8DCC8"
CREAM_LIGHT = "#F6F0E4"
CORAL = "#E4572E"
INK = "#181C26"

CARD_W, CARD_H = 297, 210
ENV_W, ENV_H = 220, 110
FOLD = 148.5


def esc(s):
    return html.escape(s, quote=True)


def mix(a, b, t):
    aa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    bb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02X%02X%02X" % tuple(int(round(aa[i] + (bb[i] - aa[i]) * t)) for i in range(3))


def pt(mm_size):
    return mm_size * 25.4 / 72


def T(x, y_pdf, s, size_pt, color, tracking=0.0, bold=False, anchor=None,
      height=CARD_H, opacity=None):
    fs = pt(size_pt)
    y = height - y_pdf
    attrs = [f'x="{x:.3f}"', f'y="{y:.3f}"', f'font-size="{fs:.3f}"',
             f'fill="{color}"']
    if bold:
        attrs.append('font-weight="700"')
    if tracking:
        attrs.append(f'letter-spacing="{tracking * fs:.3f}"')
    if anchor:
        attrs.append(f'text-anchor="{anchor}"')
    if opacity is not None:
        attrs.append(f'fill-opacity="{opacity}"')
    return f'<text {" ".join(attrs)}>{esc(s)}</text>'


def L(x1, y1_pdf, x2, y2_pdf, color, w=0.8, dash=None, height=CARD_H,
      opacity=None):
    y1 = height - y1_pdf
    y2 = height - y2_pdf
    extra = ""
    if dash:
        extra += f' stroke-dasharray="{dash}"'
    if opacity is not None:
        extra += f' fill-opacity="{opacity}" stroke-opacity="{opacity}"'
    return (f'<line x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" '
            f'stroke="{color}" stroke-width="{pt(w):.3f}"{extra}/>')


def R(x, y_pdf, w, h, color, rx=0, height=CARD_H, opacity=None, stroke=None,
      sw=0.5):
    y = height - y_pdf - h
    extra = f' rx="{rx}"' if rx else ""
    fill = f'fill="{color}"' if color else 'fill="none"'
    if opacity is not None:
        extra += f' fill-opacity="{opacity}"'
    if stroke:
        extra += f' stroke="{stroke}" stroke-width="{pt(sw):.3f}"'
    return (f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" '
            f'{fill}{extra}/>')


def C(cx, cy_pdf, r, color, w=0.8, height=CARD_H, fill="none", opacity=None):
    cy = height - cy_pdf
    extra = ""
    if opacity is not None:
        extra += f' stroke-opacity="{opacity}" fill-opacity="{opacity}"'
    return (f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{r:.3f}" fill="{fill}" '
            f'stroke="{color}" stroke-width="{pt(w):.3f}"{extra}/>')


def QR(x, y_pdf, size, height=CARD_H):
    """Deterministic, non-scannable QR placeholder (vector modules)."""
    out = [R(x, y_pdf, size, size, CREAM_LIGHT, rx=2, height=height,
             stroke=NAVY, sw=0.5)]
    pad = size * 0.09
    inner = size - 2 * pad
    modules = 25
    m = inner / modules
    seed = hashlib.sha256(b"member-space-open-day-demo-qr").digest()
    for row in range(modules):
        for col in range(modules):
            v = seed[(row * modules + col) % len(seed)] ^ (row * 7 + col * 13)
            if v % 5 in (0, 1):
                bx = x + pad + col * m
                by = y_pdf + size - pad - (row + 1) * m
                out.append(R(bx, by, m * 0.96, m * 0.96, NAVY, height=height))
    # three finder patterns, drawn after the modules
    for fx, fy in ((0, 0), (modules - 7, 0), (0, modules - 7)):
        bx = x + pad + fx * m
        by = y_pdf + size - pad - (fy + 7) * m
        out.append(R(bx, by, 7 * m, 7 * m, CREAM_LIGHT, height=height,
                     stroke=NAVY, sw=0.4))
        out.append(R(bx + m, by + m, 5 * m, 5 * m, NAVY, height=height))
        out.append(R(bx + 2 * m, by + 2 * m, 3 * m, 3 * m, CREAM_LIGHT,
                     height=height))
        out.append(R(bx + 3 * m, by + 3 * m, 1 * m, 1 * m, NAVY,
                     height=height))
    out.append(R(x + (size - size * 0.86) / 2, y_pdf + size / 2 - 2.5,
                 size * 0.86, 5, CREAM_LIGHT, rx=1, height=height,
                 stroke=NAVY, sw=0.35))
    out.append(T(x + size / 2, y_pdf + size / 2, "DEMO", 5.2, NAVY,
                 tracking=0.20, anchor="middle", height=height))
    return "\n".join(out)


def svg_open(w, h, title, desc):
    return [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" '
        f'viewBox="0 0 {w} {h}" version="1.1">',
        f"<title>{esc(title)}</title>",
        f"<desc>{esc(desc)}</desc>",
        "<style>",
        "@font-face{font-family:'NotoSC';src:url('../assets/fonts/NotoSansSC-Regular.ttf');}",
        "@font-face{font-family:'NotoSCB';src:url('../assets/fonts/NotoSansSC-Bold.ttf');}",
        "text{font-family:'NotoSC','Noto Sans SC',sans-serif;}",
        "text.b{font-family:'NotoSCB','Noto Sans SC',sans-serif;}",
        "</style>",
    ]


def svg_close():
    return "</svg>"


def defs_card():
    return [
        '<defs>',
        '<linearGradient id="navy" x1="0" y1="0" x2="0" y2="1">',
        f'<stop offset="0" stop-color="{NAVY}"/>',
        f'<stop offset="1" stop-color="{NAVY_DEEP}"/>',
        '</linearGradient>',
        '<linearGradient id="cream" x1="0" y1="0" x2="0" y2="1">',
        f'<stop offset="0" stop-color="{CREAM_LIGHT}"/>',
        f'<stop offset="1" stop-color="{CREAM}"/>',
        '</linearGradient>',
        '</defs>',
    ]


def card_outer():
    parts = svg_open(CARD_W, CARD_H,
                     "会员空间平台 · 上线开放日 / 对折卡外页 (297 × 210 mm)",
                     "Unfolded 297 × 210 mm, fold at 148.5 mm. Trim artwork; the "
                     "production PDF carries 3 mm bleed. Colours are RGB preview "
                     "tokens; output uses DeviceCMYK.")
    parts += defs_card()
    parts.append(f'<rect x="0" y="0" width="{CARD_W}" height="{CARD_H}" fill="url(#navy)"/>')
    parts.append('<g id="back-cover">')
    parts.append(C(18, 190, 3.2, CREAM, 1.1))
    parts.append(C(18, 190, 0.65, CORAL, 0, fill=CORAL))
    parts.append(T(24, 189, "会员空间平台", 9, CREAM, tracking=0.10))
    for i in range(6):
        for j in range(5):
            parts.append(C(22 + i * 4.2, 210 - (164 + j * 4.2), 0.5,
                           mix(NAVY, CREAM, 0.22), 0, fill=mix(NAVY, CREAM, 0.22)))
    parts.append(T(18, 24, "OPEN DAY", 7, CREAM, tracking=0.24))
    parts.append(T(18, 18, "INVITATION · 2026", 6.5, CREAM, tracking=0.18,
                   opacity=0.8))
    parts.append('</g>')
    parts.append('<g id="front-cover" transform="translate(148.5,0)">')
    cx, cy = 103.5, 60
    for r, w, col in ((62, 0.9, mix(NAVY, CREAM, 0.10)),
                      (48, 0.5, mix(NAVY, CREAM, 0.17)),
                      (34, 2.4, mix(NAVY, CREAM, 0.10)),
                      (22, 0.5, mix(NAVY, CREAM, 0.17))):
        parts.append(C(cx, 210 - cy, r, col, w))
    # coral arc bottom-left to right of the portal, sampled to avoid SVG arc
    # sweep ambiguity (a polyline is exact in every renderer)
    r = 48
    pts = []
    for deg in range(205, 321, 2):
        a = math.radians(deg)
        pts.append((cx + r * math.cos(a), 60 - r * math.sin(a)))
    d = "M " + " L ".join(f"{x:.3f} {y:.3f}" for x, y in pts)
    parts.append(f'<path d="{d}" fill="none" stroke="{CORAL}" '
                 f'stroke-width="{pt(1.5):.3f}"/>')
    parts.append(T(17.5, 190, "INVITATION · 2026", 7.5, CREAM, tracking=0.18,
                   opacity=0.8))
    parts.append(T(17.5, 172, "会员空间平台", 13, CREAM, tracking=0.12))
    parts.append(L(17.5, 166, 47.5, 166, CORAL, 1.4, height=CARD_H))
    parts.append(T(17.5, 138, "上线开放日", 46, CREAM, tracking=0.01, bold=True))
    parts.append(T(17.5, 120, "OPEN DAY", 18, CORAL, tracking=0.26, bold=True))
    parts.append(T(17.5, 108, "从场地运营，到产业资源连接", 9.5, CREAM,
                   tracking=0.02, opacity=0.52))
    parts.append(L(17.5, 103, 101.5, 103, CREAM, 0.4, opacity=0.4))
    parts.append(T(17.5, 82, "2026 年 12 月 20 日 14:00", 11.5, CREAM,
                   tracking=0.02))
    parts.append(T(17.5, 73, "示例城市 · 示例场地（占位）", 8.5, CREAM,
                   tracking=0.02, opacity=0.58))
    parts.append(T(17.5, 26, "凭邀请函入场 · 预留席位", 7, CREAM,
                   tracking=0.06, opacity=0.55))
    parts.append('</g>')
    parts.append(f'<g id="fold-guide" opacity="0.35">'
                 f'{L(FOLD, 0, FOLD, 210, CREAM, 0.5, dash="2 2", height=CARD_H)}'
                 f'</g>')
    parts.append(svg_close())
    return "\n".join(parts)


def card_inner():
    parts = svg_open(CARD_W, CARD_H,
                     "会员空间平台 · 上线开放日 / 对折卡内页 (297 × 210 mm)",
                     "Unfolded 297 × 210 mm, fold at 148.5 mm. Left: greeting. "
                     "Right: agenda and registration. Production PDF carries 3 mm bleed.")
    parts += defs_card()
    parts.append(f'<rect x="0" y="0" width="{CARD_W}" height="{CARD_H}" fill="url(#cream)"/>')
    # left page
    parts.append('<g id="greeting">')
    parts.append(T(20, 188, "INVITATION / 邀请函", 7, INK, tracking=0.14))
    parts.append(L(20, 184, 48, 184, CORAL, 1.2, height=CARD_H))
    parts.append(T(20, 172, "尊敬的嘉宾：", 10.5, NAVY, bold=True))
    body = [
        "您好。会员空间平台将在 2026 年 12 月 20 日 14:00，于示例城市 ·",
        "示例场地（占位）举办上线开放日。",
        "第一期建设成果将首次完整呈现：会员数据中台、知识库与 SOP 工作台、",
        "资源对接与商机流转、招商工作台、会员端与官网，以及一组 AI 辅助工具。",
        "我们期待与您一起，把场地运营升级为产业资源连接。敬请光临。",
    ]
    y = 158
    for i, ln in enumerate(body):
        parts.append(T(20, y, ln, 8.6, INK, tracking=0.0))
        y -= 5.0
        if i in (1, 3):
            y -= 2.0
    parts.append(T(20, 38, "会员空间平台运营团队", 9.5, NAVY, bold=True))
    parts.append(T(20, 31, "2026 年 12 月", 8, INK, opacity=0.62))
    parts.append('</g>')
    # right page
    parts.append('<g id="agenda">')
    parts.append(T(171, 188, "AGENDA / 议程", 9, CORAL, tracking=0.16))
    parts.append(L(171, 184, 200, 184, CORAL, 1.2, height=CARD_H))
    items = [
        ("14:00", "签到与空间导览", "领取会员手册，参观共享办公与洽谈区"),
        ("14:30", "平台发布", "会员数据中台、资源对接与商机流转首发"),
        ("15:10", "主题分享", "从场地运营到产业资源连接"),
        ("15:50", "自由洽谈", "会员企业一对一资源对接"),
        ("16:30", "冷餐交流", "预留席位，凭邀请函入场"),
    ]
    yy = 173
    for i, (t, title, desc) in enumerate(items):
        parts.append(T(171, yy, t, 7.2, CORAL, tracking=0.02, bold=True))
        parts.append(T(184, yy, title, 10, NAVY, tracking=0.01, bold=True))
        parts.append(T(184, yy - 5.2, desc, 7.0, INK, tracking=0.0, opacity=0.60))
        yy -= 19.5
    parts.append(L(171, 67, 244, 67, INK, 0.4, opacity=0.25, height=CARD_H))
    parts.append(T(171, 59, "扫码报名 · 预留席位", 9, NAVY, bold=True,
                   tracking=0.02))
    parts.append(T(171, 51, "报名截止 12 月 18 日", 7, INK, opacity=0.62))
    parts.append(T(171, 45, "凭邀请函入场", 7, INK, opacity=0.62))
    parts.append(QR(250, 45, 30, height=CARD_H))
    parts.append(T(265, 42, "报名二维码占位", 6, INK, opacity=0.62,
                   anchor="middle"))
    parts.append('</g>')
    parts.append(f'<g id="fold-guide" opacity="0.35">'
                 f'{L(FOLD, 0, FOLD, 210, NAVY, 0.5, dash="2 2", height=CARD_H)}'
                 f'</g>')
    parts.append(svg_close())
    return "\n".join(parts)


def envelope():
    parts = svg_open(ENV_W, ENV_H,
                     "会员空间平台 · 上线开放日 / DL 信封 (220 × 110 mm)",
                     "DL 220 × 110 mm trim artwork. Production PDF page is "
                     "226 × 116 mm with 3 mm bleed and a DeviceCMYK raster/vector mix.")
    parts += defs_card()
    # re-map cream gradient viewport for the shorter page (SVG objectBoundingBox
    # is not used, so the same 0..1 gradient still fills the rect correctly)
    parts.append(f'<rect x="0" y="0" width="{ENV_W}" height="{ENV_H}" fill="url(#cream)"/>')
    cx, cy = 232, 18
    for r, w, t in ((58, 0.7, 0.10), (44, 0.5, 0.14), (30, 2.0, 0.09)):
        parts.append(C(cx, ENV_H - cy, r, mix(CREAM, NAVY, t), w, height=ENV_H))
    a0, a1 = math.radians(150), math.radians(260)
    r = 58
    sx = cx + r * math.cos(a0)
    sy = cy - r * math.sin(a0)
    ex = cx + r * math.cos(a1)
    ey = cy - r * math.sin(a1)
    parts.append(f'<path d="M {sx:.3f} {sy:.3f} A {r} {r} 0 0 1 {ex:.3f} {ey:.3f}" '
                 f'fill="none" stroke="{CORAL}" stroke-width="{pt(1.0):.3f}" opacity="0.45"/>')
    parts.append(L(8, ENV_H - 8, 212, ENV_H - 8, mix(CREAM, NAVY, 0.12), 0.35, height=ENV_H))
    # logo / placeholder mark
    parts.append(C(18, 96, 3.0, NAVY, 0.9, height=ENV_H))
    parts.append(C(18, 96, 0.6, CORAL, 0, fill=CORAL))
    parts.append(T(24, 95, "会员空间平台", 9, NAVY, tracking=0.10, height=ENV_H))
    parts.append(T(24, 88, "OPEN DAY · 2026", 6, INK, tracking=0.16, height=ENV_H, opacity=0.60))
    parts.append(L(18, 82, 46, 82, CORAL, 1.0, height=ENV_H))
    # recipient placeholder frame and writing lines
    parts.append(R(92, 44, 100, 44, None, rx=2, height=ENV_H, stroke=NAVY, sw=0.6))
    parts.append(T(96, 82, "收件人（占位）", 6.5, INK, height=ENV_H, opacity=0.55))
    for i in range(3):
        parts.append(L(98, 73 - i * 9, 186, 73 - i * 9, INK, 0.35, height=ENV_H, opacity=0.30))
    # stamp placeholder
    parts.append(R(204, 91, 15, 18, None, height=ENV_H, stroke=NAVY, sw=0.5))
    parts.append(T(211.5, 99, "邮票位", 4.8, INK, height=ENV_H, opacity=0.55,
                   anchor="middle"))
    # sender placeholder
    parts.append(T(18, 30, "寄件人（占位）", 6.5, INK, height=ENV_H, opacity=0.55))
    for i in range(2):
        parts.append(L(18, 25 - i * 5.5, 70, 25 - i * 5.5, INK, 0.35, height=ENV_H, opacity=0.30))
    parts.append(T(18, 14, "本信封为演示样例，地址与人物均为虚构。", 5, INK,
                   height=ENV_H, opacity=0.50))
    parts.append(T(220, 14, "OPEN DAY 2026", 5.5, INK, tracking=0.14,
                   height=ENV_H, opacity=0.50, anchor="end"))
    parts.append(svg_close())
    return "\n".join(parts)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        "card-297x210-fold.svg": card_outer(),
        "card-297x210-inner.svg": card_inner(),
        "envelope-dl-220x110.svg": envelope(),
    }
    for name, content in files.items():
        p = OUT / name
        p.write_text(content, encoding="utf-8")
        print("wrote", p.name, p.stat().st_size, "bytes")
    import xml.etree.ElementTree as ET
    for name in files:
        ET.parse(OUT / name)
        print("xml ok", name)


if __name__ == "__main__":
    main()
