# -*- coding: utf-8 -*-
"""Serialise the invitation design to editable SVG templates."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

import design

ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / "invite" / "tpl"


def hx(rgb):
    return "#%02X%02X%02X" % rgb


def _c(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def ph(name):
    return "$" + "{" + name + "}"


def text(x, y, s, size, fill, tracking=0.0, bold=False, anchor="start"):
    weight = "700" if bold else "400"
    ls = f' letter-spacing="{tracking * size:.2f}"' if tracking else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="NotoSansSC, sans-serif" '
            f'font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}"{ls}>{esc(s)}</text>')


def rect(x0, y0, x1, y1, fill, radius=0, stroke=None, sw=0):
    w, h = x1 - x0, y1 - y0
    r = f' rx="{radius}" ry="{radius}"' if radius else ""
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return (f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w:.1f}" height="{h:.1f}"'
            f'{r} fill="{fill}"{st}/>')


def circle(cx, cy, r, stroke=None, sw=0, fill="none"):
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}"{st}/>'


def line(x0, y0, x1, y1, stroke, sw=1):
    return (f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>')


def arc(cx, cy, r, a0, a1, stroke, sw):
    rad = math.radians
    x0, y0 = cx + r * math.cos(rad(a0)), cy + r * math.sin(rad(a0))
    x1, y1 = cx + r * math.cos(rad(a1)), cy + r * math.sin(rad(a1))
    big = 1 if abs(a1 - a0) > 180 else 0
    return (f'<path d="M {x0:.1f} {y0:.1f} A {r:.1f} {r:.1f} 0 {big} 1 '
            f'{x1:.1f} {y1:.1f}" fill="none" stroke="{stroke}" stroke-width="{sw}"/>')


def qr_group(x, y, size):
    pad = size * 0.09
    inner = size - 2 * pad
    modules = 25
    m = inner / modules
    seed = hashlib.sha256(b"member-space-open-day-demo-qr").digest()
    out = [rect(x, y, x + size, y + size, "#F6F0E4", radius=8)]
    for row in range(modules):
        for col in range(modules):
            v = seed[(row * modules + col) % len(seed)] ^ (row * 7 + col * 13)
            if v % 5 in (0, 1):
                x0 = x + pad + col * m
                y0 = y + pad + row * m
                out.append(rect(x0, y0, x0 + m, y0 + m, hx(design.NAVY)))
    for fx, fy in ((0, 0), (modules - 7, 0), (0, modules - 7)):
        bx = x + pad + fx * m
        by = y + pad + fy * m
        out.append(rect(bx, by, bx + 7 * m, by + 7 * m, "#F6F0E4",
                        stroke=hx(design.NAVY), sw=1.2))
        out.append(rect(bx + m, by + m, bx + 6 * m, by + 6 * m, hx(design.NAVY)))
        out.append(rect(bx + 2 * m, by + 2 * m, bx + 5 * m, by + 5 * m, "#F6F0E4"))
        out.append(rect(bx + 3 * m, by + 3 * m, bx + 4 * m, by + 4 * m, hx(design.NAVY)))
    lw, lh = size * 0.86, 30
    lx, ly = x + (size - lw) / 2, y + size / 2 - lh / 2
    out.append(rect(lx, ly, lx + lw, ly + lh, "#F6F0E4", radius=6,
                    stroke=hx(design.NAVY), sw=1))
    out.append(text(x + size / 2, ly + 20, "DEMO", 15, hx(design.NAVY),
                    tracking=0.18, anchor="middle"))
    out.append(text(x + size / 2, y + size + 22, "报名二维码占位", 14,
                    hx(_c(design.NAVY, design.CREAM, 0.62)), tracking=0.02,
                    anchor="middle"))
    return "\n".join(out)


def hero(cx, cy, k=1.0):
    soft = hx(_c(design.NAVY, design.CREAM, 0.16))
    faint = hx(_c(design.NAVY, design.CREAM, 0.09))
    band = hx(_c(design.NAVY, design.CREAM, 0.10))
    out = [circle(cx, cy, 292 * k, stroke=faint, sw=2.2),
           circle(cx, cy, 246 * k, stroke=soft, sw=1.4),
           circle(cx, cy, 196 * k, stroke=band, sw=8),
           circle(cx, cy, 132 * k, stroke=soft, sw=1.4),
           circle(cx, cy, 82 * k, stroke=faint, sw=2.2),
           arc(cx, cy, 246 * k, 208, 322, hx(design.CORAL), 4),
           circle(cx, cy, 132 * k, fill=hx(_c(design.NAVY, design.CREAM, 0.055))),
           circle(cx + 248 * k, cy - 16 * k, 10 * k, fill=hx(design.CORAL))]
    for i in range(5):
        for j in range(4):
            out.append(circle(cx - 300 * k + i * 18 * k,
                              cy + 150 * k + j * 18 * k, 1.6,
                              fill=hx(_c(design.NAVY, design.CREAM, 0.28))))
    return "\n".join(out)


def header():
    return "\n".join([
        circle(86, 92, 20, stroke=hx(design.CREAM), sw=2),
        circle(86, 92, 2, fill=hx(design.CORAL)),
        text(118, 100, ph("brand"), 26, hx(_c(design.NAVY, design.CREAM, 0.92)),
             tracking=0.14),
        text(1002, 100, "INVITATION · 2026", 17,
             hx(_c(design.NAVY, design.CREAM, 0.46)), tracking=0.16,
             anchor="end"),
    ])


def vertical_hero():
    return "\n".join([
        text(72, 236, "OPEN DAY / 邀请函", 26,
             hx(_c(design.NAVY, design.CREAM, 0.82)), tracking=0.14),
        rect(72, 260, 136, 263, hx(design.CORAL)),
        text(70, 396, ph("event"), 112, hx(design.CREAM), tracking=0.01, bold=True),
        text(74, 462, "OPEN DAY", 38, hx(design.CORAL), tracking=0.28, bold=True),
        text(74, 520, ph("tagline"), 27, hx(_c(design.NAVY, design.CREAM, 0.68)),
             tracking=0.04),
        line(72, 568, 566, 568, hx(_c(design.NAVY, design.CREAM, 0.22)), 1),
        rect(72, 660, 75, 748, hx(design.CORAL)),
        text(96, 692, ph("date"), 31, hx(design.CREAM), tracking=0.02),
        text(96, 732, ph("venue"), 24, hx(_c(design.NAVY, design.CREAM, 0.64)),
             tracking=0.02),
    ])


def agenda_block(start_y=846, row=104, count=4):
    out = [text(72, start_y - 28, "AGENDA / 议程", 19, hx(design.CORAL),
                tracking=0.18)]
    for i in range(count):
        yy = start_y + i * row
        out.append(text(72, yy + 8, f"{i + 1:02d}", 17,
                        hx(_c(design.NAVY, design.CREAM, 0.46)),
                        tracking=0.08, bold=True))
        out.append(line(116, yy - 12, 116, yy + 46,
                        hx(_c(design.NAVY, design.CREAM, 0.24)), 1))
        out.append(text(136, yy + 6, ph("agenda%d_title" % (i + 1)), 33,
                        hx(design.CREAM), tracking=0.02, bold=True))
        out.append(text(136, yy + 42, ph("agenda%d_desc" % (i + 1)), 21,
                        hx(_c(design.NAVY, design.CREAM, 0.64)), tracking=0.02))
    return "\n".join(out)


def guest_panel(y=1290, h=280):
    cx, cy, r = 902, y + 142, 72
    return "\n".join([
        rect(62, y, 1018, y + h, hx(design.CREAM), radius=22),
        rect(62, y, 68, y + h, hx(design.CORAL)),
        circle(cx, cy, r, stroke=hx(_c(design.CREAM, design.NAVY, 0.55)), sw=1.4),
        circle(cx, cy, r - 7, stroke=hx(_c(design.CREAM, design.NAVY, 0.28)), sw=0.8),
        text(cx, cy - 2, "OPEN", 12, hx(_c(design.CREAM, design.NAVY, 0.55)),
             tracking=0.14, anchor="middle"),
        text(cx, cy + 16, "DAY", 12, hx(_c(design.CREAM, design.NAVY, 0.55)),
             tracking=0.14, anchor="middle"),
        text(cx, cy + 38, "2026", 11, hx(_c(design.CREAM, design.NAVY, 0.40)),
             tracking=0.10, anchor="middle"),
        text(990, y + 34, "（虚构）演示", 15, hx(_c(design.CREAM, design.NAVY, 0.45)),
             tracking=0.04, anchor="end"),
        text(110, y + 48, "致 · INVITED GUEST", 16,
             hx(_c(design.CREAM, design.NAVY, 0.50)), tracking=0.12),
        text(110, y + 150, ph("name"), 72, hx(design.NAVY), tracking=0.02, bold=True),
        rect(110, y + 170, 156, y + 173, hx(design.CORAL)),
        text(110, y + 226, ph("company"), 40, hx(_c(design.CREAM, design.NAVY, 0.85)),
             tracking=0.01),
    ])


def footer(y=1884):
    return "\n".join([
        text(72, y, "本邀请函为演示样例，人物与企业均为虚构。", 14,
             hx(_c(design.NAVY, design.CREAM, 0.42)), tracking=0.02),
        text(1008, y, "OPEN DAY 2026", 14, hx(_c(design.NAVY, design.CREAM, 0.42)),
             tracking=0.14, anchor="end"),
    ])


def doc(w, h, body, title):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <title>{title}</title>
  <desc>Editable variables: brand, event, tagline, date, venue, name, company,
  agenda1_title ... agenda5_desc. Replace the text node content, keep the
  attributes. Name auto-fit sizes 96/88/80/72, box 460px.</desc>
  <defs>
    <style type="text/css">
      @font-face {{ font-family: "NotoSansSC"; font-weight: 400;
        src: url("../../assets/fonts/NotoSansSC-Regular.ttf") format("truetype"); }}
      @font-face {{ font-family: "NotoSansSC"; font-weight: 700;
        src: url("../../assets/fonts/NotoSansSC-Bold.ttf") format("truetype"); }}
    </style>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{hx(design.NAVY)}"/>
      <stop offset="1" stop-color="{hx(design.NAVY_DEEP)}"/>
    </linearGradient>
  </defs>
  <rect width="{w}" height="{h}" fill="url(#bg)"/>
{body}
</svg>
"""


def build_vertical():
    body = "\n".join([
        hero(930, 330, 0.92),
        header(),
        vertical_hero(),
        agenda_block(846, 104, 4),
        guest_panel(1290, 280),
        text(72, 1676, "扫码报名 · 预留席位", 34, hx(design.CREAM),
             tracking=0.02, bold=True),
        text(72, 1716, "报名截止 12 月 18 日 · 凭邀请函入场", 21,
             hx(_c(design.NAVY, design.CREAM, 0.64)), tracking=0.02),
        text(72, 1752, "席位有限，敬请回复确认", 21,
             hx(_c(design.NAVY, design.CREAM, 0.64)), tracking=0.02),
        qr_group(792, 1622, 204),
        footer(1884),
    ])
    return doc(1080, 1920, body, "会员空间平台 · 上线开放日 / 竖版 1080×1920")


def build_long():
    rows = []
    for i in range(5):
        rows.append("\n".join([
            text(72, 922 + i * 260, ["14:00", "14:30", "15:10", "15:50", "16:30"][i],
                 24, hx(design.CORAL), tracking=0.06, bold=True),
            circle(150, 916 + i * 260, 6, fill=hx(design.CORAL)),
            text(204, 922 + i * 260, ph("agenda%d_title" % (i + 1)), 38,
                 hx(design.CREAM), tracking=0.02, bold=True),
            text(204, 966 + i * 260, ph("agenda%d_desc" % (i + 1)), 23,
                 hx(_c(design.NAVY, design.CREAM, 0.64)), tracking=0.02),
        ]))
    body = "\n".join([
        hero(940, 390, 1.0),
        header(),
        vertical_hero(),
        text(72, 812, "AGENDA / 议程时间轴", 20, hx(design.CORAL), tracking=0.16),
        line(72, 832, 1008, 832, hx(_c(design.NAVY, design.CREAM, 0.16)), 1),
        line(150, 884, 150, 2236, hx(_c(design.NAVY, design.CREAM, 0.26)), 2),
        "\n".join(rows),
        rect(72, 2300, 120, 2304, hx(design.CORAL)),
        text(72, 2360, ph("tagline"), 42, hx(design.CREAM), tracking=0.02, bold=True),
        text(72, 2404, "OPEN DAY · 2026 · INVITATION", 18,
             hx(_c(design.NAVY, design.CREAM, 0.44)), tracking=0.16),
        guest_panel(2480, 280),
        text(72, 2862, "扫码报名 · 预留席位", 34, hx(design.CREAM),
             tracking=0.02, bold=True),
        text(72, 2904, "报名截止 12 月 18 日 · 凭邀请函入场", 21,
             hx(_c(design.NAVY, design.CREAM, 0.64)), tracking=0.02),
        text(72, 2940, "席位有限，敬请回复确认", 21,
             hx(_c(design.NAVY, design.CREAM, 0.64)), tracking=0.02),
        qr_group(792, 2812, 190),
        footer(3150),
    ])
    return doc(1080, 3200, body, "会员空间平台 · 上线开放日 / 长图 1080×3200")


def main():
    TPL.mkdir(parents=True, exist_ok=True)
    v = build_vertical()
    l = build_long()
    (TPL / "vertical-1080x1920.svg").write_text(v, encoding="utf-8")
    (TPL / "long-1080x3200.svg").write_text(l, encoding="utf-8")
    print("wrote", TPL / "vertical-1080x1920.svg", len(v), "bytes")
    print("wrote", TPL / "long-1080x3200.svg", len(l), "bytes")


if __name__ == "__main__":
    main()
