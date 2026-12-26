#!/usr/bin/env python3
"""Build folio-cjk: render content/*.md + content/config.json into dist/.

Stdlib only. Markdown support is intentionally small: front-matter,
paragraphs, ## headings, > blockquotes, - lists. Bilingual paragraphs:
a paragraph containing CJK goes to the zh block, pure-Latin to en; both
are emitted with data-zh/data-en toggling handled by runtime/reader.js
via paired .prose blocks shown/hidden by html[lang].
"""
import html, json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
CJK = re.compile(r"[一-鿿]")

CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
       "script-src 'self' 'unsafe-inline'; font-src 'self' data:; "
       "connect-src 'self'; base-uri 'self'; frame-ancestors 'none'")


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


def render_chapter(meta, body):
    blocks = [b for b in re.split(r"\n\s*\n", body) if b.strip()]
    zh = [render_block(b) for b in blocks if CJK.search(b)]
    en = [render_block(b) for b in blocks if not CJK.search(b)]
    cid = meta.get("id", "chapter")
    extra = ""
    if cid == "spread":  # demo chrono + tiles + price table modules
        extra = """
<div class="secthead"><p class="kick" data-zh="年表示例" data-en="Chronology demo">年表示例</p>
<h2 data-zh="年表" data-en="Chronology">年表</h2></div>
<ol class="chrono">
<li><time>1960</time><span data-zh="示例年份一——換成你的事件。" data-en="Sample year one — replace with your event.">示例年份一——換成你的事件。</span></li>
<li><time>1965</time><span data-zh="示例年份二。" data-en="Sample year two.">示例年份二。</span></li>
<li><time>1969</time><span data-zh="示例年份三。" data-en="Sample year three.">示例年份三。</span></li>
</ol>
<div class="filterbar">
<button data-filter="all" aria-pressed="true" data-zh="全部" data-en="All">全部</button>
<button data-filter="street" aria-pressed="false" data-zh="街景" data-en="Street">街景</button>
<button data-filter="print" aria-pressed="false" data-zh="印刷品" data-en="Print">印刷品</button>
</div>
<div class="tiles">
<article class="tile" data-tags="street"><div class="ph">IMAGE</div><h3 data-zh="圖磚示例一" data-en="Tile sample one">圖磚示例一</h3><p class="caption">street</p></article>
<article class="tile" data-tags="print"><div class="ph">IMAGE</div><h3 data-zh="圖磚示例二" data-en="Tile sample two">圖磚示例二</h3><p class="caption">print</p></article>
<article class="tile" data-tags="street print"><div class="ph">IMAGE</div><h3 data-zh="圖磚示例三" data-en="Tile sample three">圖磚示例三</h3><p class="caption">street · print</p></article>
</div>
<div class="wrap"><table class="price-table"><caption data-zh="價格表示例（等寬數字）" data-en="Price table demo (tabular numerals)">價格表示例（等寬數字）</caption>
<tr><th>Item</th><th>Price</th></tr><tr><td>Sample A</td><td>$ 1.20</td></tr>
<tr><td>Sample B</td><td>$ 12.00</td></tr></table></div>"""
    return f"""<section class="page" id="{cid}">
<div class="secthead"><p class="kick" data-zh="{html.escape(meta.get('kick_zh',''))}" data-en="{html.escape(meta.get('kick_en',''))}">{html.escape(meta.get('kick_zh',''))}</p>
<h2 data-zh="{html.escape(meta.get('title_zh',''))}" data-en="{html.escape(meta.get('title_en',''))}">{html.escape(meta.get('title_zh',''))}</h2></div>
<div class="letter prose" lang="zh-Hant">{''.join(zh)}</div>
<div class="letter prose" lang="en">{''.join(en)}</div>
{extra}
</section>"""


def main():
    config = json.loads((ROOT / "content/config.json").read_text(encoding="utf-8"))
    chapters, nav = [], []
    for md in sorted((ROOT / "content").glob("chapter-*.md")):
        meta, body = parse_md(md)
        chapters.append(render_chapter(meta, body))
        nav.append(
            f'<button data-chapter="{meta.get("id")}" '
            f'data-zh="{html.escape(meta.get("title_zh",""))}" '
            f'data-en="{html.escape(meta.get("title_en",""))}">'
            f'{html.escape(meta.get("title_zh",""))}</button>')
    template = (ROOT / "templates/page.html").read_text(encoding="utf-8")
    page = (template
            .replace("{{TITLE}}", html.escape(config["title"]))
            .replace("{{TITLE_ZH}}", html.escape(config["title"]))
            .replace("{{TITLE_EN}}", html.escape(config.get("titleEn", config["title"])))
            .replace("{{DESCRIPTION}}", "A bilingual CJK city-reader template.")
            .replace("{{CONFIG_JSON}}", json.dumps(config, ensure_ascii=False))
            .replace("{{CHAPTER_NAV}}", "".join(nav))
            .replace("{{CHAPTERS}}", "\n".join(chapters)))
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    (DIST / "index.html").write_text(page, encoding="utf-8")
    for d in ("theme", "runtime"):
        shutil.copytree(ROOT / d, DIST / d)
    (DIST / "config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    (DIST / "_headers").write_text(f"/*\n  Content-Security-Policy: {CSP}\n  X-Content-Type-Options: nosniff\n", encoding="utf-8")
    print(f"Built {DIST}/index.html ({len(page)} bytes), {len(chapters)} chapters")


if __name__ == "__main__":
    main()
