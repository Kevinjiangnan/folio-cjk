# folio-cjk

雙語（中／英）城市讀本範本：紙紋底色、嚴格中文禁則、標點擠壓，以及 hero / letter / spread / chrono / tiles 五種版式模組。A bilingual CJK city-reader template with paper texture, strict kinsoku line-breaking, punctuation compression, and five layout modules.

**線上預覽 / Live preview:** https://kevinjiangnan.github.io/folio-cjk/

## 本地跑起來（3 條命令）
git clone https://github.com/Kevinjiangnan/folio-cjk.git && cd folio-cjk
python3 scripts/build.py
python3 -m http.server -d dist 8000

## 版式模組用法
hero 全屏開場 .hero .display .lede；letter 書信窄欄 .letter .prose；spread 對頁 .spread .sp-img .sp-copy；chrono 年表 .chrono time；tiles 圖磚牆 .tiles .tile[data-tags]。截圖以預覽站為準。

## 結構
theme/ tokens.css typography.css layout.css components.css
runtime/ reader.js
content/ config.json + chapter-*.md
templates/ page.html
scripts/ build.py subset_fonts.py optimize_images.py

內容：content/chapter-*.md front-matter定義id與中英標題，正文自動分流中英。圖片放content/images/跑optimize_images.py生成800/1600 WebP，字體子集見subset_fonts.py。

## 排版要點
配色 #eee4cf / #f5eddd / #d8c8a9 / #1d1d1a，SVG紙紋；line-break:strict、text-justify:inter-character、text-spacing-trim:space-all、palt/halt；中文1.9/36em英文1.65/62ch；tabular-nums；斷點640/900/1200/1440；Noto Serif TC × Noto Sans TC。

## 授權
MIT © Kevinjiangnan。示例文字為原創。
