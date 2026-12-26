# folio-cjk

雙語（中／英）城市讀本範本：紙紋底色、嚴格中文禁則、標點擠壓，
以及 hero / letter / spread / chrono / tiles 五種版式模組。
A bilingual CJK city-reader template with paper texture, strict
kinsoku line-breaking, punctuation compression, and five layout modules.

**線上預覽 / Live preview:** https://kevinjiangnan.github.io/folio-cjk/

## 本地跑起來（3 條命令）

```bash
git clone https://github.com/Kevinjiangnan/folio-cjk.git && cd folio-cjk
python3 scripts/build.py
python3 -m http.server -d dist 8000   # open http://localhost:8000
```

## 版式模組用法

| 模組 | 用途 | 關鍵 class |
|---|---|---|
| hero | 全屏開場，大展示字負字距 | `.hero .display .lede` |
| letter | 書信式窄欄正文，微傾斜紙面 | `.letter .prose` |
| spread | 對頁：圖固定、正文滾動 | `.spread .sp-img .sp-copy` |
| chrono | 年表，等寬數字對齊 | `.chrono time` |
| tiles | 圖磚牆，可按標籤篩選、點開燈箱 | `.tiles .tile[data-tags]` |

截圖：部署後以預覽站為準（hero 開場、letter 章節、spread/chrono/tiles 章節各一）。

## 結構

```
theme/      tokens.css · typography.css · layout.css · components.css
           fonts/（Noto Serif TC 演示子集 woff2 + fonts.css，已掛載）
runtime/    reader.js（雙語切換／章節／篩選／抽屜／燈箱／字體懶載入）
content/    config.json + data.json + chapter-*.md（front-matter + 中英段落）
           images/（3 張原創演示 SVG）
templates/  page.html
scripts/    build.py · subset_fonts.py · optimize_images.py
```

內容寫法：`content/chapter-*.md` 以 front-matter 定義 id 與中英標題；
正文每段以顯式標記分流語言——段首寫 `<!-- zh -->` 或 `<!-- en -->`
（`[zh]` / `[en]` 前綴亦可），英文段落裏夾中文字也不會錯分。
無標記的舊段落回退到「含中文歸中文版、純英文歸英文版」的啟發式判定，
混合語言段落請務必加標記。

結構化模組（spread 對頁／chrono 年表／tiles 圖磚／價格表）是數據不是
代碼：寫在 `content/data.json`，以章節 id 為鍵，章節有什麼模組就渲染
什麼模組，`build.py` 不寫死任何示例數據。spread 的圖片、圖注與正文，
年表條目、圖磚與篩選標籤、價格表行列都在該文件裏改。

演示自帶 3 張原創 SVG 在 `content/images/`（spread 對頁圖 + 圖磚圖，
燈箱可直接點開）。換自己的圖片也放這裏，跑 `scripts/optimize_images.py`
生成 800/1600 WebP（原圖不進發布分支）。

## 字體子集（Windows／Mac 預覽一致）

不掛子集時，Windows 回退微軟正黑體、Mac 回退宋體／蘋方，同一頁字形、
字寬、斷行都不一致。演示已自帶一份精簡 Noto Serif TC 子集
（`theme/fonts/noto-serif-tc.subset.woff2`，僅演示用字，
`content/config.json` 的 `fontCss` 已指向 `theme/fonts/fonts.css`），
Windows／Mac 預覽一致。倉庫不附字體源文件（數 MB，不要提交）；
換內容出現新字後，按下面步驟重跑子集：

```bash
# 1. 從 Google Fonts 下載 Noto Serif TC（及需要的 Noto Sans TC）
pip install fonttools brotli
python3 scripts/build.py   # 先構建，子集按 dist + content 實際用字掃描
python3 scripts/subset_fonts.py --font path/to/NotoSerifTC.ttf
#    產出 theme/fonts/noto-serif-tc.subset.woff2（通常數十 KB）+ fonts.css
# 2. 確認 content/config.json 的 "fontCss": "theme/fonts/fonts.css"（演示已設），再構建
python3 scripts/build.py
```

子集 woff2 可以提交進倉庫；新增內容出現新字後重跑子集腳本即可。

## 排版要點

- 配色 `#eee4cf / #f5eddd / #d8c8a9 / #1d1d1a`，紅藍綠黃點綴，SVG 紙紋噪點
- 插圖配色須與頁面配色匹配：選圖／製圖先對紙面底色與點綴色，
  圖片當圖版處理（編號＋出處＋圖注），不貼與版面脫節的素材圖
- `line-break: strict`、`text-justify: inter-character`、
  正文只用 `text-spacing-trim: space-all`（漸進）收標點空隙，
  `palt`/`halt` 標點擠壓只用於標題，避免兩端對齊正文字距發擠
- 中文正文 1.9 / 36em，英文 1.65 / 62ch；32px 以下中文標題正字距
- 年表與價格表 `tabular-nums`；四個斷點 640 / 900 / 1200 / 1440
- 字體配對：Noto Serif TC（展示＋正文）× Noto Sans TC（標籤／導航／圖注）

## 參考示例

- [動畫批評日刊 · Anime Critique Daily](https://anime-critique-daily.onthrees.workers.dev)
  ——參考本設計風格做的刊物站：紙面底＋朱紅、超大刊名配豎排字、
  英文眉題、圖片作圖版（編號＋出處）、插圖配色與頁面配色匹配

## 授權

MIT © Kevinjiangnan。示例文字為原創；使用時請換上你自己的內容與圖片，
並確認其授權。
