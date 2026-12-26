#!/usr/bin/env python3
"""Build folio-cjk: render content/*.md + content/config.json into dist/.

Stdlib only. Markdown support is intentionally small: front-matter,
paragraphs, ## headings, > blockquotes, - lists.

Bilingual paragraphs use explicit language markers, one per block:

    <!-- zh --> 中文段落……
    <!-- en --> English paragraph, even if it quotes a word like 紙.

The ``[zh]`` / ``[en]`` prefix forms are also accepted. Unmarked blocks
fall back to the legacy heuristic (contains CJK -> zh, else en), which
misclassifies mixed-language paragraphs, so new content should be marked.

Structured modules (spread / chrono / tiles / price table) are data, not
code: they are read from content/data.json, keyed by chapter id, e.g.
{"spread": {"spread": {...}, "chrono": {...}, "tiles": {...},
            "prices": {...}}}. A chapter renders whichever modules its
data entry provides, in that order. No chapter id is special-cased.
"""
import html, json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
CJK = re.compile(r"[一-鿿]")
LANG_MARKER = re.compile(r"^\s*(?:<!--\s*(zh|en)\s*-->|\[(zh|en)\])\s*", re.I)

CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
       "script-src 'self' 'unsafe-inline'; font-src 'self' data:; "
       "connect-src 'self'; base-uri 'self'; frame-ancestors 'none'")


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def bilingual(zh, en, tag="span", cls=""):
    """Element whose text reader.js swaps via data-zh/data-en."""
    cls_attr = f' class="{cls}"' if cls else ""
    return (f'<{tag}{cls_attr} data-zh="{esc(zh)}" data-en="{esc(en)}">'
            f'{esc(zh)}</{tag}>')


def parse_md(path: Path):
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    if text.startswith("---"):
        _, fm, body = text.split("---", 2)
        for line in fm.strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    return meta, body.strip()


def split_lang(block: str):
    """Return (lang, text): explicit marker wins, CJK heuristic is fallback."""
    m = LANG_MARKER.match(block)
    if m:
        return (m.group(1) or m.group(2)).lower(), block[m.end():].strip()
    return ("zh" if CJK.search(block) else "en"), block.strip()


def render_block(block: str) -> str:
    block = block.strip()
    if block.startswith("## "):
        return f"<h3>{html.escape(block[3:])}</h3>"
    if block.startswith("> "):
        return f"<blockquote>{html.escape(block[2:])}</blockquote>"
    if block.startswith("- "):
        items = "".join(f"<li>{html.escape(l[2:])}</li>" for l in block.splitlines())
        return f"<ul>{items}</ul>"
    return f"<p>{html.escape(block)}</p>"


def render_prose(blocks, lang):
    attr = "zh-Hant" if lang == "zh" else "en"
    inner = "".join(render_block(b) for b in blocks)
    return f'<div class="prose" lang="{attr}">{inner}</div>'


# --- structured modules, rendered purely from content/data.json ---

def render_spread(data: dict) -> str:
    img = data.get("image", {})
    if img.get("src"):
        visual = (f'<img src="{esc(img["src"])}" alt="{esc(img.get("alt_zh", ""))}" '
                  f'data-alt-zh="{esc(img.get("alt_zh", ""))}" '
                  f'data-alt-en="{esc(img.get("alt_en", ""))}" '
                  f'loading="lazy" data-lightbox>')
    else:
        visual = esc(img.get("placeholder", "IMAGE"))
    copy = data.get("copy", {})
    zh_html = render_prose(copy.get("zh", []), "zh")
    en_html = render_prose(copy.get("en", []), "en")
    return f"""<div class="spread">
<figure class="sp-img"><div class="ph">{visual}</div>
<figcaption class="caption">{bilingual(img.get('caption_zh', ''), img.get('caption_en', ''))}</figcaption></figure>
<div class="sp-copy">{zh_html}{en_html}</div>
</div>"""


def render_chrono(data: dict) -> str:
    items = "".join(
        f'<li><time>{esc(it.get("time", ""))}</time>'
        f'{bilingual(it.get("zh", ""), it.get("en", ""))}</li>'
        for it in data.get("items", []))
    return f"""<div class="secthead">{bilingual(data.get('kick_zh', ''), data.get('kick_en', ''), 'p', 'kick')}
{bilingual(data.get('title_zh', ''), data.get('title_en', ''), 'h2')}</div>
<ol class="chrono">{items}</ol>"""


def render_tiles(data: dict) -> str:
    filters = data.get("filters", [])
    bar = ""
    if filters:
        buttons = "".join(
            f'<button data-filter="{esc(f.get("tag", "all"))}" '
            f'aria-pressed="{str(i == 0).lower()}" '
            f'data-zh="{esc(f.get("zh", ""))}" data-en="{esc(f.get("en", ""))}">'
            f'{esc(f.get("zh", ""))}</button>'
            for i, f in enumerate(filters))
        bar = f'<div class="filterbar">{buttons}</div>'
    tiles = []
    for t in data.get("items", []):
        tags = t.get("tags", [])
        if isinstance(tags, str):
            tags = tags.split()
        if t.get("image"):
            visual = (f'<img src="{esc(t["image"])}" '
                      f'alt="{esc(t.get("alt_zh", t.get("title_zh", "")))}" '
                      f'data-alt-zh="{esc(t.get("alt_zh", t.get("title_zh", "")))}" '
                      f'data-alt-en="{esc(t.get("alt_en", t.get("title_en", "")))}" '
                      f'loading="lazy">')
        else:
            visual = esc(t.get("placeholder", "IMAGE"))
        tiles.append(
            f'<article class="tile" data-tags="{esc(" ".join(tags))}">'
            f'<div class="ph">{visual}</div>'
            f'{bilingual(t.get("title_zh", ""), t.get("title_en", ""), "h3")}'
            f'<p class="caption">{esc(t.get("caption", " · ".join(tags)))}</p>'
            f'</article>')
    return f'{bar}<div class="tiles">{"".join(tiles)}</div>'


def render_prices(data: dict) -> str:
    cols_zh = data.get("columns_zh") or data.get("columns", [])
    cols_en = data.get("columns_en") or data.get("columns", [])
    head = "".join(
        f'<th scope="col" data-zh="{esc(zh)}" data-en="{esc(en)}">{esc(zh)}</th>'
        for zh, en in zip(cols_zh, cols_en))
    rows = "".join(
        "<tr>" + "".join(f"<td>{esc(cell)}</td>" for cell in row) + "</tr>"
        for row in data.get("rows", []))
    caption = bilingual(data.get("caption_zh", ""), data.get("caption_en", ""),
                         "caption")
    return (f'<div class="wrap"><table class="price-table">{caption}'
            f'<thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>')


MODULE_RENDERERS = (("spread", render_spread), ("chrono", render_chrono),
                    ("tiles", render_tiles), ("prices", render_prices))


def render_modules(entry: dict) -> str:
    return "\n".join(render(entry[key]) for key, render in MODULE_RENDERERS
                     if isinstance(entry.get(key), dict))


def render_chapter(meta, body, modules=None):
    blocks = [b for b in re.split(r"\n\s*\n", body) if b.strip()]
    zh, en = [], []
    for block in blocks:
        lang, text = split_lang(block)
        (zh if lang == "zh" else en).append(text)
    cid = meta.get("id", "chapter")
    extra = render_modules(modules or {})
    return f"""<section class="page" id="{esc(cid)}">
<div class="secthead">{bilingual(meta.get('kick_zh', ''), meta.get('kick_en', ''), 'p', 'kick')}
{bilingual(meta.get('title_zh', ''), meta.get('title_en', ''), 'h2')}</div>
<div class="letter">{render_prose(zh, 'zh')}{render_prose(en, 'en')}</div>
{extra}
</section>"""


def main():
    config = json.loads((ROOT / "content/config.json").read_text(encoding="utf-8"))
    data_path = ROOT / "content/data.json"
    data = (json.loads(data_path.read_text(encoding="utf-8"))
            if data_path.exists() else {})
    chapters, nav = [], []
    for md in sorted((ROOT / "content").glob("chapter-*.md")):
        meta, body = parse_md(md)
        chapters.append(render_chapter(meta, body, data.get(meta.get("id"), {})))
        nav.append(
            f'<button data-chapter="{esc(meta.get("id", ""))}" '
            f'data-zh="{esc(meta.get("title_zh", ""))}" '
            f'data-en="{esc(meta.get("title_en", ""))}">'
            f'{esc(meta.get("title_zh", ""))}</button>')
    template = (ROOT / "templates/page.html").read_text(encoding="utf-8")
    # Escape </ so a config value containing "</script>" cannot break out
    # of the inline <script> block in templates/page.html.
    config_json = json.dumps(config, ensure_ascii=False).replace("</", "<\\/")
    page = (template
            .replace("{{TITLE}}", html.escape(config["title"]))
            .replace("{{TITLE_ZH}}", html.escape(config["title"]))
            .replace("{{TITLE_EN}}", html.escape(config.get("titleEn", config["title"])))
            .replace("{{DESCRIPTION}}", "A bilingual CJK city-reader template.")
            .replace("{{CONFIG_JSON}}", config_json)
            .replace("{{CHAPTER_NAV}}", "".join(nav))
            .replace("{{CHAPTERS}}", "\n".join(chapters)))
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    (DIST / "index.html").write_text(page, encoding="utf-8")
    for d in ("theme", "runtime"):
        shutil.copytree(ROOT / d, DIST / d)
    images = ROOT / "content/images"
    if images.is_dir():
        shutil.copytree(images, DIST / "images",
                        ignore=shutil.ignore_patterns("originals"))
    (DIST / "config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    (DIST / "_headers").write_text(f"/*\n  Content-Security-Policy: {CSP}\n  X-Content-Type-Options: nosniff\n", encoding="utf-8")
    print(f"Built {DIST}/index.html ({len(page)} bytes), {len(chapters)} chapters")


if __name__ == "__main__":
    main()
