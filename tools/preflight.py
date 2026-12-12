# -*- coding: utf-8 -*-
"""Print preflight for the folded card and the DL envelope.

Checks, per page:
  * MediaBox size against the production spec
  * BleedBox == MediaBox and TrimBox inset by exactly 3 mm on all sides
  * content streams use only CMYK operators (no rg / RG / g / G / sc / scn)
  * every image XObject is DeviceCMYK and resolves to >= 300 effective dpi
  * every font resource is embedded (FontFile / FontFile2 / FontFile3)
  * pypdf independently re-reads the same page boxes

Writes print/preflight.log (last line PREFLIGHT_OK on success) and
print/preflight-screenshot.png (the console output rendered as an image).
"""

from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

import pikepdf
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = ROOT / "print" / "preflight.log"
SHOT_PATH = ROOT / "print" / "preflight-screenshot.png"
MM = 72 / 25.4
TOL = 0.02  # mm

EXPECTED = {
    "card.pdf": {"page": (303, 216), "trim": (297, 210), "dpi": 300},
    "envelope.pdf": {"page": (226, 116), "trim": (220, 110), "dpi": 300},
}

RGB_OPS = {"rg", "RG", "g", "G", "sc", "SC", "scn", "SCN"}
C, M, Y, K = 0, 1, 2, 3


def mmv(v):
    return float(v) / MM


def boxes_mm(box):
    x0, y0, x1, y1 = [float(v) for v in box]
    return (mmv(x1 - x0), mmv(y1 - y0))


def matrix_mul(a, b):
    # 3x3 affine, PDF array order [a b c d e f]; row-vector convention
    return [
        a[0] * b[0] + a[1] * b[2],
        a[0] * b[1] + a[1] * b[3],
        a[2] * b[0] + a[3] * b[2],
        a[2] * b[1] + a[3] * b[3],
        a[4] * b[0] + a[5] * b[2] + b[4],
        a[4] * b[1] + a[5] * b[3] + b[5],
    ]


def scan_content(page, resources):
    """Return (ops, images, texts). images = list of (name, xobj, width_pt, height_pt)."""
    ops = {}
    images = []
    texts = 0
    ctm = [1, 0, 0, 1, 0, 0]
    stack = []
    xobjects = resources.get("/XObject", {})
    for inst in pikepdf.parse_content_stream(page):
        op = str(inst.operator)
        ops[op] = ops.get(op, 0) + 1
        if op == "q":
            stack.append(list(ctm))
        elif op == "Q":
            if stack:
                ctm = stack.pop()
        elif op == "cm":
            try:
                m = [float(str(x)) for x in inst.operands]
            except Exception:
                continue
            ctm = matrix_mul(ctm, m)
        elif op in ("Tj", "TJ", "'", '"'):
            texts += 1
        elif op == "Do":
            name = str(inst.operands[0])
            obj = xobjects.get(name)
            if obj is None:
                continue
            if obj.get("/Subtype") == "/Image":
                wpt = math.hypot(ctm[0], ctm[1])
                hpt = math.hypot(ctm[3], ctm[4])
                images.append((name, obj, wpt, hpt))
            elif obj.get("/Subtype") == "/Form":
                # not used by this build, but report it as a nested form
                images.append((name, obj, math.hypot(ctm[0], ctm[1]),
                               math.hypot(ctm[3], ctm[4])))
    return ops, images, texts


def font_embedded(font):
    subtype = str(font.get("/Subtype"))
    desc = font.get("/FontDescriptor")
    if desc is None and font.get("/DescendantFonts"):
        try:
            desc = font["/DescendantFonts"][0].get("/FontDescriptor")
        except Exception:
            desc = None
    if desc is None:
        return False, subtype
    for key in ("/FontFile", "/FontFile2", "/FontFile3"):
        if desc.get(key) is not None:
            return True, subtype
    return False, subtype


def check_pdf(path, report):
    spec = EXPECTED.get(path.name)
    report.append("")
    report.append("PREFLIGHT  " + str(path.relative_to(ROOT)).replace("\\", "/"))
    if spec is None:
        report.append("  FAIL unknown file, no production spec")
        return False
    ok = True
    reader = PdfReader(str(path))
    with pikepdf.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            lines = []
            mb = [float(v) for v in page.MediaBox]
            bw, bh = boxes_mm(page.MediaBox)
            exp_w, exp_h = spec["page"]
            size_ok = abs(bw - exp_w) <= TOL and abs(bh - exp_h) <= TOL
            trim = page.TrimBox
            tw, th = boxes_mm(trim) if trim is not None else (0, 0)
            exp_tw, exp_th = spec["trim"]
            trim_ok = (trim is not None and abs(tw - exp_tw) <= TOL
                       and abs(th - exp_th) <= TOL)
            bleed = page.BleedBox
            bleed_ok = bleed is not None and [float(v) for v in bleed] == mb
            deltas = []
            if trim is not None:
                deltas = [mmv(float(trim[0]) - mb[0]), mmv(float(trim[1]) - mb[1]),
                          mmv(mb[2] - float(trim[2])), mmv(mb[3] - float(trim[3]))]
                deltas_ok = all(abs(d - 3.0) <= TOL for d in deltas)
            else:
                deltas_ok = False
            lines.append(
                f"  page {i}/{len(pdf.pages)}  MediaBox {bw:.2f}x{bh:.2f} mm  "
                f"BleedBox {bw:.2f}x{bh:.2f} mm  TrimBox {tw:.2f}x{th:.2f} mm  "
                f"bleed {deltas[0]:.2f}/{deltas[1]:.2f}/{deltas[2]:.2f}/{deltas[3]:.2f} mm"
                if deltas else
                f"  page {i}/{len(pdf.pages)}  MediaBox {bw:.2f}x{bh:.2f} mm  no TrimBox"
            )
            if not (size_ok and trim_ok and bleed_ok and deltas_ok):
                ok = False
                lines.append("    FAIL page box / bleed mismatch")
            # content colour operators
            ops, images, texts = scan_content(page, page.Resources)
            rgb = sum(ops.get(op, 0) for op in RGB_OPS)
            kcount = ops.get("k", 0) + ops.get("K", 0)
            lines.append(f"    color   CMYK ops k/K={kcount}  RGB/gray ops={rgb}  "
                         f"other ops={sorted(op for op in ops if op not in ('k','K') and op not in RGB_OPS)}")
            if rgb:
                ok = False
                lines.append("    FAIL found non-CMYK colour operator")
            # images
            if not images:
                ok = False
                lines.append("    FAIL no image XObject found; effective dpi cannot be measured")
            for name, obj, wpt, hpt in images:
                cs = obj.get("/ColorSpace")
                wpix = int(obj.get("/Width", 0))
                hpix = int(obj.get("/Height", 0))
                if wpt <= 0 or hpt <= 0:
                    ok = False
                    lines.append(f"    FAIL image {name}: zero placement")
                    continue
                dpi_x = wpix / (wpt / 72)
                dpi_y = hpix / (hpt / 72)
                dpi = min(dpi_x, dpi_y)
                cmyk = str(cs) == "/DeviceCMYK"
                if not cmyk:
                    ok = False
                if dpi < spec["dpi"] - 0.5:
                    ok = False
                lines.append(
                    f"    image   {name}  cs={cs}  {wpix}x{hpix} px  "
                    f"placed {mmv(wpt):.2f}x{mmv(hpt):.2f} mm  "
                    f"effective {dpi_x:.1f}/{dpi_y:.1f} dpi  "
                    f"{'OK' if cmyk and dpi >= spec['dpi'] - 0.5 else 'FAIL'}"
                )
            # fonts
            fonts = page.Resources.get("/Font", {})
            total = 0
            embedded = 0
            names = []
            for key, font in fonts.items():
                total += 1
                emb, subtype = font_embedded(font)
                base = str(font.get("/BaseFont", key))
                names.append(f"{base}({subtype},{'embedded' if emb else 'NOT-EMBEDDED'})")
                if emb:
                    embedded += 1
                else:
                    ok = False
            if total == 0:
                ok = False
                lines.append("    FAIL no font resources (text would be missing)")
            lines.append(f"    fonts   {embedded}/{total} embedded: " + ", ".join(names))
            if texts == 0:
                ok = False
                lines.append("    FAIL no text operators found")
            else:
                lines.append(f"    text    vector text operators={texts}  (not rasterised)")
            # pypdf cross-check
            p = reader.pages[i - 1]
            lines.append(
                f"    pypdf   MediaBox {mmv(float(p.mediabox.width)):.2f}x"
                f"{mmv(float(p.mediabox.height)):.2f} mm  "
                f"TrimBox {mmv(float(p.trimbox.width)):.2f}x"
                f"{mmv(float(p.trimbox.height)):.2f} mm"
            )
            report.extend(lines)
    report.append("  RESULT  " + ("OK" if ok else "FAIL"))
    return ok


def screenshot(log_text, path):
    from PIL import Image, ImageDraw, ImageFont
    font_path = Path("C:/Windows/Fonts/consola.ttf")
    if not font_path.exists():
        font_path = Path("C:/Windows/Fonts/cour.ttf")
    font = ImageFont.truetype(str(font_path), 25)
    small = ImageFont.truetype(str(font_path), 16)
    raw_lines = log_text.rstrip("\n").splitlines()
    lines = []
    for ln in raw_lines:
        if len(ln) <= 126:
            lines.append(ln)
            continue
        rest = ln
        first = True
        while len(rest) > 126:
            lines.append(rest[:126] if first else "      " + rest[:120])
            rest = rest[126:] if first else rest[120:]
            first = False
        if rest:
            lines.append(("      " if not first else "") + rest)
    width = 2100
    pad = 22
    line_h = 30
    head_h = 58
    height = head_h + pad * 2 + line_h * len(lines) + 20
    img = Image.new("RGB", (width, height), (12, 16, 24))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, head_h], fill=(30, 38, 54))
    d.ellipse([18, 18, 34, 34], fill=(228, 87, 46))
    d.ellipse([44, 18, 60, 34], fill=(232, 220, 200))
    d.ellipse([70, 18, 86, 34], fill=(84, 104, 134))
    d.text((102, 19), "pwsh -NoProfile  -  tools/preflight.py", font=small,
           fill=(232, 220, 200))
    d.text((18, head_h + 14), "$ python tools/preflight.py print/card.pdf print/envelope.pdf",
           font=font, fill=(150, 200, 160))
    y = head_h + 14 + line_h
    for ln in lines:
        color = (198, 208, 222)
        if "FAIL" in ln:
            color = (255, 110, 90)
        elif "RESULT  OK" in ln or "PREFLIGHT_OK" in ln:
            color = (120, 230, 160)
        elif ln.startswith("PREFLIGHT "):
            color = (232, 220, 200)
        d.text((18, y), ln, font=font, fill=color)
        y += line_h
    img.save(path, "PNG", optimize=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("pdfs", nargs="*", default=[str(ROOT / "print" / "card.pdf"),
                                                 str(ROOT / "print" / "envelope.pdf")])
    ap.add_argument("--log", default=str(LOG_PATH))
    ap.add_argument("--screenshot", default=str(SHOT_PATH))
    args = ap.parse_args(argv)
    pdfs = [Path(p) for p in args.pdfs]
    report = ["PREFLIGHT  ClawHunt 2699  print production check",
              "python tools/preflight.py -- pikepdf + pypdf, MM=72/25.4"]
    all_ok = True
    for p in pdfs:
        if not p.exists():
            report.append(f"  FAIL missing {p}")
            all_ok = False
            continue
        all_ok = check_pdf(p, report) and all_ok
    report.append("")
    if all_ok:
        report.append("PREFLIGHT_OK")
    else:
        report.append("PREFLIGHT_FAIL")
    text = "\n".join(report) + "\n"
    Path(args.log).parent.mkdir(parents=True, exist_ok=True)
    Path(args.log).write_text(text, encoding="utf-8")
    screenshot(text, Path(args.screenshot))
    print(text, end="")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
