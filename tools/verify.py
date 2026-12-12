# -*- coding: utf-8 -*-
"""One-command acceptance check for ClawHunt 2699.

AC1  twenty 1080 x 1920 PNGs (spec size); 20 unique names and companies from guests.csv
AC2  every name bbox <= 460 px, wrap=false; 2-char 96 px / 6-char 72 px samples
AC3  real preflight: DeviceCMYK, 3 mm bleed, 300 dpi, embedded fonts, screenshot
AC4  fictional-data scan: wordlist hits 0, name suffix, company prefix, envelope
     placeholder only, no phone numbers, no internal files in the repo root

Exit 0 and print VERIFY_OK only when all four groups pass.
"""

from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pypdf
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MM = 72 / 25.4
FAILS = []
NOTES = []


def ok(cond, label, detail=""):
    if cond:
        NOTES.append("  OK   " + label + (("  " + detail) if detail else ""))
        return True
    FAILS.append(label + (("  " + detail) if detail else ""))
    NOTES.append("  FAIL " + label + (("  " + detail) if detail else ""))
    return False


def norm(s):
    return re.sub(r"\s+", "", s or "")


def mm(v):
    return float(v) / MM


def file_text(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def pdf_text(path):
    try:
        reader = pypdf.PdfReader(str(path))
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    except Exception:
        return ""


def check_ac1():
    csv_path = ROOT / "invite" / "data" / "guests.csv"
    png_dir = ROOT / "invite" / "out" / "png"
    report_path = ROOT / "invite" / "fit-report.json"
    ok(csv_path.exists(), "AC1 guests.csv exists", str(csv_path))
    ok(report_path.exists(), "AC1 fit-report.json exists", str(report_path))
    if not (csv_path.exists() and report_path.exists()):
        return
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    ok(len(rows) == 20, "AC1 guests.csv rows == 20", str(len(rows)))
    names = [r.get("name", "") for r in rows]
    companies = [r.get("company", "") for r in rows]
    ok(len(set(names)) == 20, "AC1 20 unique names", str(len(set(names))))
    ok(len(set(companies)) == 20, "AC1 20 unique companies", str(len(set(companies))))
    ok(all(n.endswith("（虚构）") for n in names), "AC1 every name ends （虚构）")
    ok(all(c.startswith("示例") for c in companies), "AC1 every company starts 示例")
    displays = [n[:-4] if n.endswith("（虚构）") else n for n in names]
    ok(all(2 <= len(d) <= 6 for d in displays), "AC1 display names 2..6 chars",
       str([len(d) for d in displays]))
    ok(len(set(displays)) == 20, "AC1 20 unique display names")
    tags = [r.get("tag", "") for r in rows]
    ok(tags.count("2char") == 1, "AC1 exactly one 2char tag", str(tags.count("2char")))
    ok(tags.count("6char") == 1, "AC1 exactly one 6char tag", str(tags.count("6char")))

    pngs = sorted(png_dir.glob("invite-*.png"))
    ok(len(pngs) == 20, "AC1 PNG count == 20", str(len(pngs)))
    for p in pngs:
        try:
            with Image.open(p) as im:
                ok(im.size == (1080, 1920), "AC1 PNG size 1080x1920 " + p.name,
                   str(im.size))
                ok(im.format == "PNG", "AC1 PNG format " + p.name, str(im.format))
        except Exception as exc:
            ok(False, "AC1 PNG readable " + p.name, repr(exc))
        ok(p.stat().st_size > 200_000, "AC1 PNG non-trivial bytes " + p.name,
           str(p.stat().st_size))

    report = json.loads(report_path.read_text(encoding="utf-8"))
    guests = report.get("guests", [])
    ok(len(guests) == 20, "AC1 report guests == 20", str(len(guests)))
    ok(report.get("count") == 20, "AC1 report count == 20", str(report.get("count")))
    report_names = [g.get("name", "") for g in guests]
    report_companies = [g.get("company", "") for g in guests]
    ok(report_names == names, "AC1 report name order matches CSV")
    ok(report_companies == companies, "AC1 report company order matches CSV")
    ok(len(set(report_names)) == 20, "AC1 report 20 unique names")
    ok(len(set(report_companies)) == 20, "AC1 report 20 unique companies")
    for g in guests:
        fp = ROOT / g.get("file", "")
        ok(fp.exists(), "AC1 report file exists " + g.get("file", ""))
    expected = {p.name for p in pngs}
    reported = {Path(g.get("file", "")).name for g in guests}
    ok(expected == reported, "AC1 report files == disk PNG set")


def check_ac2():
    report_path = ROOT / "invite" / "fit-report.json"
    if not report_path.exists():
        ok(False, "AC2 fit-report.json exists")
        return
    report = json.loads(report_path.read_text(encoding="utf-8"))
    guests = report.get("guests", [])
    if len(guests) != 20:
        ok(False, "AC2 20 report rows", str(len(guests)))
        return
    bboxes = []
    sizes = []
    for g in guests:
        name = g.get("display_name", "")
        bbox = float(g.get("bbox_width", 0))
        bboxes.append(bbox)
        sizes.append(g.get("name_font_size"))
        ok(bbox <= 460 + 1e-6, "AC2 bbox <= 460 " + name, f"{bbox}")
        ok(g.get("box_width") == 460, "AC2 box_width == 460 " + name,
           str(g.get("box_width")))
        ok(g.get("overflow") is False, "AC2 overflow false " + name)
        ok(g.get("wrap") is False, "AC2 wrap false " + name)
        ok(g.get("truncated") is False, "AC2 truncated false " + name)
        ok(g.get("name_font_size") in (96, 88, 80, 72),
           "AC2 font size in 96/88/80/72 " + name, str(g.get("name_font_size")))
        ok(2 <= int(g.get("name_chars", 0)) <= 6, "AC2 name chars 2..6 " + name,
           str(g.get("name_chars")))
        ok(float(g.get("company_width", 0)) <= 560 + 1e-6,
           "AC2 company width <= 560 " + name, str(g.get("company_width")))
        ok(g.get("company_truncated") is False, "AC2 company not truncated " + name)
    ok(report.get("wrap_count") == 0, "AC2 report wrap_count == 0",
       str(report.get("wrap_count")))
    ok(report.get("overflow_count") == 0, "AC2 report overflow_count == 0",
       str(report.get("overflow_count")))
    two = [g for g in guests if g.get("sample") == "2char"]
    six = [g for g in guests if g.get("sample") == "6char"]
    ok(len(two) == 1, "AC2 one 2char sample row", str(len(two)))
    ok(len(six) == 1, "AC2 one 6char sample row", str(len(six)))
    if two:
        g = two[0]
        ok(g.get("name_font_size") == 96, "AC2 2char font == 96",
           str(g.get("name_font_size")))
        ok(abs(float(g.get("bbox_width")) - 193.92) <= 0.6,
           "AC2 2char bbox ~193.92", str(g.get("bbox_width")))
    if six:
        g = six[0]
        ok(g.get("name_font_size") == 72, "AC2 6char font == 72",
           str(g.get("name_font_size")))
        ok(abs(float(g.get("bbox_width")) - 439.2) <= 0.6,
           "AC2 6char bbox ~439.2", str(g.get("bbox_width")))
    ok(max(bboxes) <= 460 + 1e-6, "AC2 max bbox <= 460", f"{max(bboxes):.2f}")


def run_preflight():
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "preflight.py")],
        cwd=str(ROOT), env=env, text=True, encoding="utf-8",
        errors="replace", capture_output=True,
    )
    return proc


def page_boxes(path):
    reader = pypdf.PdfReader(str(path))
    out = []
    for p in reader.pages:
        out.append((
            mm(float(p.mediabox.width)), mm(float(p.mediabox.height)),
            mm(float(p.trimbox.width)), mm(float(p.trimbox.height)),
        ))
    return out


def check_ac3():
    proc = run_preflight()
    ok(proc.returncode == 0, "AC3 preflight exit code 0", str(proc.returncode))
    if proc.returncode != 0:
        tail = (proc.stdout or "")[-1200:] + "\n" + (proc.stderr or "")[-600:]
        NOTES.append("    preflight output tail:\n" + tail)
    log_path = ROOT / "print" / "preflight.log"
    log = file_text(log_path)
    ok(log_path.exists(), "AC3 preflight.log exists", str(log_path))
    lines = [ln for ln in log.splitlines() if ln.strip()]
    ok(bool(lines) and lines[-1].strip() == "PREFLIGHT_OK",
       "AC3 log ends PREFLIGHT_OK", lines[-1] if lines else "(empty)")
    ok("PREFLIGHT_FAIL" not in log and " FAIL" not in log, "AC3 no FAIL in log")
    ok(log.count("RGB/gray ops=0") == 3, "AC3 3 pages with RGB/gray ops=0",
       str(log.count("RGB/gray ops=0")))
    ok(log.count("DeviceCMYK") >= 3, "AC3 DeviceCMYK images >= 3",
       str(log.count("DeviceCMYK")))
    ok(log.count("effective 300.0/300.0 dpi") == 3,
       "AC3 effective dpi 300 on 3 pages",
       str(log.count("effective 300.0/300.0 dpi")))
    ok(log.count("bleed 3.00/3.00/3.00/3.00 mm") == 3,
       "AC3 3 mm bleed on 3 pages",
       str(log.count("bleed 3.00/3.00/3.00/3.00 mm")))
    ok(log.count("2/2 embedded") == 2, "AC3 card 2/2 fonts embedded",
       str(log.count("2/2 embedded")))
    ok(log.count("1/1 embedded") == 1, "AC3 envelope 1/1 font embedded",
       str(log.count("1/1 embedded")))
    ok(log.count("vector text operators") == 3, "AC3 vector text on 3 pages",
       str(log.count("vector text operators")))

    shot = ROOT / "print" / "preflight-screenshot.png"
    ok(shot.exists(), "AC3 preflight screenshot exists", str(shot))
    if shot.exists():
        try:
            with Image.open(shot) as im:
                ok(im.width >= 1000 and im.height >= 500,
                   "AC3 screenshot readable size", f"{im.width}x{im.height}")
                ok(shot.stat().st_size > 50_000, "AC3 screenshot bytes",
                   str(shot.stat().st_size))
        except Exception as exc:
            ok(False, "AC3 screenshot opens", repr(exc))

    card = ROOT / "print" / "card.pdf"
    env = ROOT / "print" / "envelope.pdf"
    ok(card.exists(), "AC3 card.pdf exists", str(card))
    ok(env.exists(), "AC3 envelope.pdf exists", str(env))
    if card.exists() and env.exists():
        cb = page_boxes(card)
        eb = page_boxes(env)
        ok(len(cb) == 2, "AC3 card.pdf 2 pages", str(len(cb)))
        ok(len(eb) == 1, "AC3 envelope.pdf 1 page", str(len(eb)))
        ok(all(abs(w - 303) <= 0.05 and abs(h - 216) <= 0.05 for w, h, _, _ in cb),
           "AC3 card MediaBox 303x216", str(cb))
        ok(all(abs(w - 297) <= 0.05 and abs(h - 210) <= 0.05 for _, _, w, h in cb),
           "AC3 card TrimBox 297x210", str(cb))
        ok(all(abs(w - 226) <= 0.05 and abs(h - 116) <= 0.05 for w, h, _, _ in eb),
           "AC3 envelope MediaBox 226x116", str(eb))
        ok(all(abs(w - 220) <= 0.05 and abs(h - 110) <= 0.05 for _, _, w, h in eb),
           "AC3 envelope TrimBox 220x110", str(eb))

        ct = norm(pdf_text(card))
        et = norm(pdf_text(env))
        ok("会员空间平台运营团队" in ct, "AC3 card signature present")
        ok("AGENDA/议程" in ct, "AC3 card agenda present")
        ok("收件人（占位）" in et, "AC3 envelope recipient placeholder present")
        ok("邮票位" in et, "AC3 envelope stamp placeholder present")


def check_ac4():
    wordlist_path = ROOT / "tools" / "wordlist.txt"
    words = [ln.strip() for ln in file_text(wordlist_path).splitlines()
             if ln.strip() and not ln.strip().startswith("#")]
    ok(bool(words), "AC4 wordlist loaded", str(len(words)))
    text_ext = {".py", ".md", ".svg", ".json", ".csv", ".txt", ".html", ".log", ".yml", ".yaml"}
    skip_parts = {".venv", ".git", "__pycache__"}
    skip_names = {"wordlist.txt", "OFL.txt"}
    hits = []
    phone_hits = []
    scanned = 0
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        if any(part in skip_parts for part in p.parts):
            continue
        if p.name in skip_names:
            continue
        if p.suffix.lower() not in text_ext:
            continue
        scanned += 1
        text = file_text(p)
        for w in words:
            if w in text:
                hits.append((str(p.relative_to(ROOT)), w))
        for m in re.finditer(r"1[3-9]\d{9}", text):
            phone_hits.append((str(p.relative_to(ROOT)), m.group(0)))
    # PDF text layers too
    for pdfp in (ROOT / "print").glob("*.pdf"):
        scanned += 1
        text = norm(pdf_text(pdfp))
        for w in words:
            if norm(w) in text:
                hits.append((str(pdfp.relative_to(ROOT)), w))
        for m in re.finditer(r"1[3-9]\d{9}", text):
            phone_hits.append((str(pdfp.relative_to(ROOT)), m.group(0)))
    ok(not hits, "AC4 wordlist hits == 0", f"scanned={scanned} hits={hits[:5]}")
    ok(not phone_hits, "AC4 phone-like hits == 0", str(phone_hits[:5]))

    # names / companies again (AC4 wording)
    csv_path = ROOT / "invite" / "data" / "guests.csv"
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    ok(all(r["name"].endswith("（虚构）") for r in rows),
       "AC4 20/20 names carry （虚构）")
    ok(all(r["company"].startswith("示例") for r in rows),
       "AC4 20/20 companies start 示例")

    # envelope: placeholder box only, no guest name printed
    et = norm(pdf_text(ROOT / "print" / "envelope.pdf"))
    ok("收件人（占位）" in et, "AC4 envelope has recipient placeholder")
    guest_names = [n[:-4] for n in (r["name"] for r in rows)]
    leaked = [n for n in guest_names if n and n in et]
    ok(not leaked, "AC4 no guest name on envelope", str(leaked[:5]))

    # repo must stay free of internal hand-off files
    for name in ("REQUIREMENT.md", "session-id.txt", "REVIEW.md", "assets.json"):
        ok(not (ROOT / name).exists(), "AC4 repo root free of " + name)


def main():
    import argparse
    ap = argparse.ArgumentParser(description="ClawHunt 2699 acceptance checks")
    ap.add_argument("--ac", choices=["1", "2", "3", "4", "all"], default="all",
                    help="run only one acceptance group")
    args = ap.parse_args()
    sections = [
        ("AC1", "twenty 1080x1920 PNGs, unique fictional guests", check_ac1),
        ("AC2", "name bbox/wrap and 2/6-char samples", check_ac2),
        ("AC3", "preflight: CMYK, bleed, dpi, fonts, screenshot", check_ac3),
        ("AC4", "fictional-data / placeholder scan", check_ac4),
    ]
    if args.ac != "all":
        sections = [s for s in sections if s[0] == "AC" + args.ac]
    for code, title, fn in sections:
        print(f"{code}  {title}")
        before = len(NOTES)
        fn()
        for line in NOTES[before:]:
            print(line)
        print()
    if FAILS:
        print(f"VERIFY_FAIL  {len(FAILS)} failed checks")
        for f in FAILS:
            print("  - " + f)
        return 1
    print("VERIFY_OK" + ("" if args.ac == "all" else "  AC" + args.ac))
    return 0


if __name__ == "__main__":
    sys.exit(main())