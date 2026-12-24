#!/usr/bin/env python3
"""Process images and render a 4-page newspaper PDF.

Usage:
  python render.py                  # render the examples/ edition to examples/sample.pdf
  python render.py examples         # same, edition directory made explicit
  python render.py --placeholders   # fill any missing holes from layout/img-template
  python render.py --previews       # also write preview-*.png next to the PDF
  python render.py --output path.pdf
  python render.py --motto "We checked your phone, so you don't have to."   # exact motto check

Raw images go in <edition>/img-raw/ using the hole names below
(any of .png/.jpg/.jpeg/.webp). Processed output is written to <edition>/img/.
"""
import argparse
import glob
import math
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageOps
from pypdf import PdfReader

REPO = os.path.dirname(os.path.abspath(__file__))
SHEETS = 4

# name: (width_in, height_in, out_w_px, out_h_px, kind, template_placeholder)
HOLES = {
    "a1-lead":    (5.21, 2.20, 1146, 484, "photo", "a1-lead.png"),
    "a1-weather": (2.46, 1.06, 541, 233, "photo", "a1-weather.png"),
    "a2-feature": (5.21, 1.85, 1146, 407, "photo", "a2-fable.png"),
    "a2-hf":      (5.21, 1.55, 1146, 341, "photo", "a2-hf.png"),
    "a3-lead":    (5.21, 1.45, 1146, 319, "photo", "a3-lead.png"),
    "a3-town":    (2.46, 0.792, 541, 174, "photo", "a3-cindy.png"),
    "comic-1":    (2.56, 2.56, 563, 563, "comic", "comic-1.png"),
    "comic-2":    (2.56, 2.56, 563, 563, "comic", "comic-2.png"),
    "comic-3":    (2.56, 2.56, 563, 563, "comic", "comic-3.png"),
    # Dense layout (layout/dense-template.html): taller leads, narrow rail photos.
    "d1-lead":    (5.21, 2.10, 1146, 462, "photo", "a1-lead.png"),
    "d2-rail":    (2.46, 0.74, 541, 163, "photo", "a1-weather.png"),
    "d3-lead":    (5.21, 1.97, 1146, 433, "photo", "a3-lead.png"),
    "d3-rail":    (2.46, 0.62, 541, 136, "photo", "a3-cindy.png"),
    "d4-rail":    (2.46, 1.04, 541, 229, "photo", "a1-weather.png"),
}


def find_weasyprint():
    for candidate in (
        os.path.join(os.path.dirname(sys.executable), "weasyprint"),
        os.path.join(sys.prefix, "bin", "weasyprint"),
    ):
        if os.path.exists(candidate):
            return candidate
    found = shutil.which("weasyprint")
    if found:
        return found
    raise SystemExit("weasyprint not found. Install requirements.txt in a virtualenv.")


def page_count(pdf_path):
    return len(PdfReader(pdf_path).pages)


def find_raw(raw_dir, name):
    for ext in ("png", "jpg", "jpeg", "webp"):
        path = os.path.join(raw_dir, f"{name}.{ext}")
        if os.path.exists(path):
            return path
    return None


def crop_to_ratio(im, ratio, shift_x=0.0, shift_y=0.0):
    """Crop (never stretch) to width/height ratio. shift in -1..1 moves the window off-center."""
    w, h = im.size
    if w / h > ratio:
        nw = round(h * ratio)
        x0 = (w - nw) / 2 * (1 + shift_x)
        return im.crop((int(x0), 0, int(x0) + nw, h))
    nh = round(w / ratio)
    y0 = (h - nh) / 2 * (1 + shift_y)
    return im.crop((0, int(y0), w, int(y0) + nh))


def newsprint(gray):
    """Lift shadows, then mix in a subtle 45-degree halftone screen. Input/Output mode L."""
    a = np.asarray(gray).astype(np.float32) / 255.0
    a = np.power(a, 0.82)
    a = 0.06 + a * 0.94
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    period = 4.2
    u = (xx + yy) / math.sqrt(2)
    v = (xx - yy) / math.sqrt(2)
    screen = np.cos(2 * math.pi * u / period) * np.cos(2 * math.pi * v / period)
    tone_weight = 4 * a * (1 - a)
    a = a + 0.07 * screen * tone_weight
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "L")


def process(name, spec, placeholders, raw_dir, out_dir, tpl_dir):
    win, hin, pw, ph, kind, tpl = spec
    dst = os.path.join(out_dir, f"{name}.png")
    raw = find_raw(raw_dir, name)
    if raw is None:
        if placeholders:
            shutil.copy(os.path.join(tpl_dir, tpl), dst)
            return "placeholder"
        raise SystemExit(
            f"MISSING raw image for {name} (expected img-raw/{name}.png). "
            "Hard gate: do not render."
        )
    im = Image.open(raw)
    im = ImageOps.exif_transpose(im).convert("RGB")
    print(f"  {name}: raw {im.size[0]}x{im.size[1]}")
    if kind == "comic":
        im = crop_to_ratio(im, 1.0)
        g = ImageOps.grayscale(im)
        g = g.point(lambda v: 255 if v > 200 else (0 if v < 90 else v))
        g = g.resize((pw, ph), Image.LANCZOS)
    else:
        im = crop_to_ratio(im, win / hin)
        g = ImageOps.grayscale(im).resize((pw, ph), Image.LANCZOS)
        g = newsprint(g)
    assert g.mode == "L"
    g.save(dst)
    return "processed"


BANNED = ["lorem", "ipsum", "placeholder", "example.org", "TODO", "TK ", ">None<"]


def qa_rules(html_path, raw_dir, motto=None, placeholders=False):
    """Hard content rules on top of the page count.

    Checks: exactly SHEETS sheets, a motto line (and, with --motto, the exact text),
    folios A1..A4, at least one image per sheet, every img/<hole>.png is a declared
    hole with an img-raw file, and no placeholder text.
    """
    import re
    text = open(html_path, encoding="utf-8").read()
    msgs, ok = [], True
    sheets = re.split(r'<section class="sheet', text)[1:]
    if len(sheets) != SHEETS:
        ok = False
        msgs.append(f"FAIL sheet count {len(sheets)} != {SHEETS}")
    else:
        msgs.append(f"ok {SHEETS} sheets")
    m = re.search(r'<div class="motto">(.*?)</div>', text, re.S)
    found = (m.group(1).strip() if m else "").replace("&#8217;", "'").replace("\u2019", "'")
    if not found:
        ok = False
        msgs.append("FAIL motto line missing")
    elif motto is not None and found != motto:
        ok = False
        msgs.append(f"FAIL motto is {found!r}, expected {motto!r}")
    else:
        msgs.append("ok motto" + (" exact" if motto is not None else " present"))
    for i in range(1, SHEETS + 1):
        if f"A{i}" not in text:
            ok = False
            msgs.append(f"FAIL folio A{i} missing")
    for i, sh in enumerate(sheets, 1):
        if "<img" not in sh:
            ok = False
            msgs.append(f"FAIL sheet A{i} has no image")
    refs = sorted(set(re.findall(r'src="img/([A-Za-z0-9_-]+)\.png"', text)))
    for r in refs:
        if r not in HOLES:
            ok = False
            msgs.append(f"FAIL img/{r}.png is not a declared hole")
        elif find_raw(raw_dir, r) is None and not placeholders:
            ok = False
            msgs.append(f"FAIL hole {r} has no img-raw file")
    msgs.append(f"ok holes referenced: {refs}")
    if "EXAMPLE EDITION" in text:
        msgs.append("skip banned-text check (fictional example edition)")
        return ok, msgs
    low = text.lower()
    for word in BANNED:
        if word.lower() in low:
            ok = False
            msgs.append(f"FAIL banned text: {word!r}")
    return ok, msgs


def needed_holes(html_path):
    """Only require holes actually referenced by the edition HTML."""
    text = open(html_path, encoding="utf-8").read()
    return {name: spec for name, spec in HOLES.items() if f"{name}.png" in text}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "edition",
        nargs="?",
        default=None,
        help="Edition directory containing edition.html and img-raw/ (default: examples/)",
    )
    parser.add_argument("--placeholders", action="store_true")
    parser.add_argument("--previews", action="store_true")
    parser.add_argument("--output", default=None, help="PDF path (default: <edition>/sample.pdf)")
    parser.add_argument(
        "--motto",
        default=None,
        help="Require this exact motto line (QA RULES). Without it, any non-empty motto passes.",
    )
    args = parser.parse_args()

    edition = args.edition
    if edition is None:
        default_examples = os.path.join(REPO, "examples")
        edition = default_examples if os.path.isdir(default_examples) else os.getcwd()
    edition = os.path.abspath(edition)

    html_path = os.path.join(edition, "edition.html")
    if not os.path.exists(html_path):
        raise SystemExit(f"No edition.html in {edition}")

    raw_dir = os.path.join(edition, "img-raw")
    out_dir = os.path.join(edition, "img")
    tpl_dir = os.path.join(REPO, "layout", "img-template")
    pdf_path = os.path.abspath(args.output) if args.output else os.path.join(edition, "sample.pdf")

    holes = needed_holes(html_path)
    if not holes:
        holes = HOLES

    os.makedirs(out_dir, exist_ok=True)
    print("Images:")
    for name, spec in holes.items():
        print(f"  {name}: {process(name, spec, args.placeholders, raw_dir, out_dir, tpl_dir)}")

    wp = find_weasyprint()
    subprocess.run([wp, html_path, pdf_path], check=True, cwd=edition)

    pages = page_count(pdf_path)

    probe_html = os.path.join(edition, "_probe.html")
    patched = open(html_path, encoding="utf-8").read().replace(
        "</head>",
        "<style>.sheet{height:auto !important;min-height:11in;overflow:visible !important}"
        ".sheet .folio-foot{position:static !important;margin-top:0.05in}</style></head>",
    )
    open(probe_html, "w", encoding="utf-8").write(patched)
    probe_pdf = os.path.join(edition, "_probe.pdf")
    subprocess.run([wp, probe_html, probe_pdf], check=True, cwd=edition)
    probe_pages = page_count(probe_pdf)
    os.remove(probe_html)
    os.remove(probe_pdf)

    if args.previews:
        for f in glob.glob(os.path.join(edition, "preview-*.png")):
            os.remove(f)
        pdftoppm = shutil.which("pdftoppm")
        if not pdftoppm:
            print("pdftoppm not found; skipped previews")
        else:
            subprocess.run(
                [pdftoppm, "-png", "-r", "150", pdf_path, os.path.join(edition, "preview")],
                check=True,
            )

    print(f"PDF: {pdf_path}\nPages: {pages} (expected {SHEETS}); overflow probe pages: {probe_pages}")
    ok = pages == SHEETS and probe_pages == SHEETS
    print("QA PAGE COUNT:", "PASS" if ok else "FAIL - a sheet overflowed; recut before delivering")
    rules_ok, rule_msgs = qa_rules(html_path, raw_dir, args.motto, args.placeholders)
    for msg in rule_msgs:
        print("  rule:", msg)
    print("QA RULES:", "PASS" if rules_ok else "FAIL")
    if args.placeholders:
        print("NOTE: placeholder render - NOT deliverable.")
    sys.exit(0 if (ok and rules_ok) else 1)


if __name__ == "__main__":
    main()
