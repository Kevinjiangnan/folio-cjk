#!/usr/bin/env python3
"""Generate 800px and 1600px WebP variants; originals never ship.

Usage:
  pip install Pillow
  python3 scripts/optimize_images.py [--src content/images] [--out dist/images]

Each source image yields <name>-800.webp and <name>-1600.webp (never
upscaled). Reference the 800px file in tiles and the 1600px file via
data-full for the lightbox.
"""
import argparse, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIDTHS = (800, 1600)
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "content/images"))
    ap.add_argument("--out", default=str(ROOT / "dist/images"))
    ap.add_argument("--quality", type=int, default=82)
    args = ap.parse_args()
    try:
        from PIL import Image
    except ImportError:
        print("Pillow not available. Install: pip install Pillow", file=sys.stderr)
        return 1
    src, out = Path(args.src), Path(args.out)
    if not src.exists():
        print(f"No source directory {src}; nothing to do.")
        return 0
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for p in sorted(src.iterdir()):
        if p.suffix.lower() not in EXTS:
            continue
        with Image.open(p) as im:
            im = im.convert("RGB")
            for w in WIDTHS:
                if im.width <= w and w != WIDTHS[0]:
                    continue
                resized = im if im.width <= w else im.resize(
                    (w, round(im.height * w / im.width)), Image.LANCZOS)
                dest = out / f"{p.stem}-{w}.webp"
                resized.save(dest, "WEBP", quality=args.quality, method=6)
                print(f"{p.name} -> {dest.name} ({dest.stat().st_size} bytes)")
                n += 1
    print(f"{n} variants written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
