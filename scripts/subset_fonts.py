#!/usr/bin/env python3
"""Subset Noto Serif/Sans TC to the glyphs actually used on the site.

Why: without a subset, Windows falls back to Microsoft JhengHei and Mac
to Songti TC / PingFang TC, so the same page renders with different
glyphs, widths and line breaks per platform. Shipping one small woff2
subset makes Windows and Mac previews match.

Usage (no font is bundled with this repo; download Noto Serif TC from
Google Fonts first — it is several MB, do not commit the source font):
  pip install fonttools brotli
  python3 scripts/build.py            # build first: chars are scanned
  python3 scripts/subset_fonts.py --font path/to/NotoSerifTC.ttf \
      [--family "Noto Serif TC"] [--out theme/fonts]

Output defaults to theme/fonts/ (not dist/, which build.py wipes on
every run; theme/ is copied into dist/). The subset woff2 is typically
tens of KB and is safe to commit. Then set "fontCss":
"theme/fonts/fonts.css" in content/config.json for lazy loading via
runtime/reader.js, and rebuild. Re-run after adding content with new
characters. Scans dist/index.html + content/*.md + content/*.json.
Without fonttools it writes the character inventory and exits non-zero
with install instructions.
"""
import argparse, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def collect_chars() -> str:
    chars = set()
    for p in [ROOT / "dist/index.html",
              *sorted((ROOT / "content").glob("*.md")),
              *sorted((ROOT / "content").glob("*.json"))]:
        if p.exists():
            chars.update(p.read_text(encoding="utf-8"))
    chars.update("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
                 "，。、；：「」『』（）《》〈〉—…·!?.,:;()[]-–—'\" ")
    return "".join(sorted(c for c in chars if not c.isspace() or c == " "))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", required=True, help="source TTF/OTF")
    ap.add_argument("--family", default="Noto Serif TC")
    ap.add_argument("--out", default=str(ROOT / "theme/fonts"),
                    help="output dir (default theme/fonts, copied to dist/)")
    args = ap.parse_args()
    text = collect_chars()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    chars_file = out / "chars.txt"
    chars_file.write_text(text, encoding="utf-8")
    print(f"{len(text)} unique characters -> {chars_file}")
    slug = re.sub(r"[^a-z0-9]+", "-", args.family.lower()).strip("-")
    woff2 = out / f"{slug}.subset.woff2"
    cmd = [sys.executable, "-m", "fontTools.subset", args.font,
           f"--text-file={chars_file}", f"--output-file={woff2}",
           "--flavor=woff2", "--layout-features=palt,halt,kern,liga"]
    try:
        subprocess.run(cmd, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("fonttools not available. Install: pip install fonttools brotli", file=sys.stderr)
        return 1
    (out / "fonts.css").write_text(
        f"@font-face{{font-family:'{args.family}';font-style:normal;"
        f"font-weight:200 900;font-display:swap;"
        f"src:url({woff2.name}) format('woff2')}}\n", encoding="utf-8")
    print(f"Wrote {woff2} ({woff2.stat().st_size} bytes) and fonts.css")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
