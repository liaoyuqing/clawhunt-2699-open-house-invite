# -*- coding: utf-8 -*-
"""Build the personalised OPEN DAY invitation PNGs from guests.csv."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import design

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT / "invite" / "data" / "guests.csv"
DEFAULT_OUT = ROOT / "invite" / "out" / "png"
DEFAULT_REPORT = ROOT / "invite" / "fit-report.json"


def path_relative(path: Path) -> str:
    """Repo-relative POSIX path, or an absolute one when outside the repo."""
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def read_guests(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    guests = []
    for i, row in enumerate(rows, start=1):
        name = (row.get("name") or "").strip()
        company = (row.get("company") or "").strip()
        pinyin = (row.get("pinyin") or f"guest{i:03d}").strip()
        tag = (row.get("tag") or "").strip()
        if not name or not company:
            raise SystemExit(f"row {i}: name/company is required")
        if not name.endswith("（虚构）"):
            raise SystemExit(f"row {i}: name must end with （虚构）: {name}")
        if not company.startswith("示例"):
            raise SystemExit(f"row {i}: company must start with 示例: {company}")
        display = name[: -len("（虚构）")]
        if not 2 <= len(display) <= 6:
            raise SystemExit(
                f"row {i}: display name must be 2-6 chars, got {len(display)}: {display}"
            )
        guests.append({
            "name": name,
            "display_name": display,
            "company": company,
            "pinyin": pinyin,
            "tag": tag,
        })
    return guests


def draw_canvas(guest, design_w, design_h, out_w, ss):
    scale = out_w / design_w
    rs = scale * ss
    w, h = int(round(design_w * rs)), int(round(design_h * rs))
    img = design.vertical_gradient(w, h, design.NAVY, design.NAVY_DEEP)
    d = ImageDraw.Draw(img)
    if design_h == design.CANVAS_H:
        design.draw_vertical(d, rs, guest)
    else:
        design.draw_long(d, rs, guest)
    target = (out_w, int(round(design_h * scale)))
    return img.resize(target, Image.LANCZOS)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Render personalised invitation PNGs")
    ap.add_argument("--csv", default=str(DEFAULT_CSV))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--report", default=str(DEFAULT_REPORT))
    ap.add_argument("--scale", type=int, default=1, help="output scale (1 = 1080x1920, spec size; 2 = 2160x3840)")
    ap.add_argument("--ss", type=int, default=2, help="supersampling factor")
    ap.add_argument("--preview-dir", default=None,
                    help="also render 1x vertical + long previews here")
    args = ap.parse_args(argv)

    # Resolve every path against the caller's cwd so relative arguments work on
    # any machine, then fall back to the repo layout when the PNGs live outside
    # the repository root (fit-report paths stay repo-relative only when possible).
    csv_path = Path(args.csv).resolve()
    out_dir = Path(args.out).resolve()
    report_path = Path(args.report).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    guests = read_guests(csv_path)
    out_w = design.CANVAS_W * args.scale
    entries = []
    for i, guest in enumerate(guests, start=1):
        slug = guest["tag"] if guest["tag"] in ("2char", "6char") else guest["pinyin"]
        filename = f"invite-{i:03d}-{slug}.png"
        img = draw_canvas(guest, design.CANVAS_W, design.CANVAS_H, out_w, args.ss)
        path = out_dir / filename
        img.save(path, "PNG", optimize=True)
        fit = design.fit_name(guest["display_name"])
        fitc = design.fit_company(guest["company"])
        entries.append({
            "index": i,
            "file": path_relative(path),
            "name": guest["name"],
            "display_name": guest["display_name"],
            "name_chars": fit["name_chars"],
            "name_font_size": fit["name_font_size"],
            "bbox_width": fit["bbox_width"],
            "ink_bbox_width": round(design.ink_bbox_width(
                guest["display_name"], fit["name_font_size"],
                design.NAME_TRACKING, bold=True), 2),
            "box_width": design.NAME_BOX,
            "overflow": fit["overflow"],
            "wrap": fit["wrap"],
            "truncated": False,
            "company": guest["company"],
            "company_chars": fitc["company_chars"],
            "company_font_size": fitc["company_font_size"],
            "company_width": fitc["company_width"],
            "company_box_width": design.COMPANY_BOX,
            "company_truncated": fitc["truncated"],
            "sample": guest["tag"],
        })
        print(f"[{i:02d}/{len(guests):02d}] {filename}  name={guest['display_name']} "
              f"size={fit['name_font_size']} width={fit['bbox_width']} "
              f"wrap={fit['wrap']} company={fitc['company_font_size']}")

    bad = [e for e in entries if e["bbox_width"] > design.NAME_BOX or e["wrap"]]
    report = {
        "canvas": {
            "design": [design.CANVAS_W, design.CANVAS_H],
            "scale": args.scale,
            "output": [out_w, design.CANVAS_H * args.scale],
            "format": "PNG RGB",
        },
        "name_rule": "width = size*chars + 0.02*size*(chars-1); sizes 96/88/80/72; box_width=460; wrap only if 72 still overflows",
        "company_rule": "sizes 48/44/40/36; box_width=560; truncate with ellipsis",
        "count": len(entries),
        "wrap_count": sum(1 for e in entries if e["wrap"]),
        "overflow_count": sum(1 for e in entries if e["bbox_width"] > design.NAME_BOX),
        "guests": entries,
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
    print(f"fit-report: {report_path}  guests={len(entries)}  wrap={len(bad)}")

    if args.preview_dir:
        pdir = Path(args.preview_dir)
        pdir.mkdir(parents=True, exist_ok=True)
        v = draw_canvas(guests[0], design.CANVAS_W, design.CANVAS_H, design.CANVAS_W, 2)
        v.save(pdir / "vertical-1080x1920.png", "PNG", optimize=True)
        l = draw_canvas(guests[0], design.CANVAS_W, design.LONG_H, design.CANVAS_W, 2)
        l.save(pdir / "long-1080x3200.png", "PNG", optimize=True)
        print(f"previews: {pdir}")

    return 0


if __name__ == "__main__":
    sys.exit(main())