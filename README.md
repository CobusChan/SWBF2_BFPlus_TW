# Battlefront Plus 繁體中文（zh-TW）翻譯
##IF you don't know ask AI LOL

[繁體中文 README](README.zh-TW.md) · English below

Unofficial Traditional Chinese (zh-TW) translation pack for **Battlefront Plus** on **KYBER V2** (Star Wars Battlefront II, 2017).

> 非官方社群專案，與 Battlefront Plus 團隊及 Armchair Developers（KYBER / Maxima）無關。

## 目前進度

- 已抽取 Battlefront Plus（v11.1.2a，75 個 `.fbmod`）全部 **2,470 條**字串（`data/strings_en.json`）。
- 已完成第一版繁中翻譯（GPU／Google Translate 初稿 + 術語修正；**未經人工逐條校對**）：
  - `data/zh_mt.json`：機器翻譯原始快取
  - `data/strings_zh.json`：套用術語修正後的正式翻譯（hash + en + zh）
- 已打包成 `dist/BFPlus-zhTW.fbmod`（130 KB）。
- 已完成 KYBER 語言 PoC：令 KYBER 以 `EAGameLocale=zh_TW` 啟動，遊戲原生繁中介面、CJK 字型可正常顯示。

## 為何需要 PoC？

1. KYBER V2 強制用英文 client 啟動遊戲。
2. KYBER 的 ModLoader 在合併翻譯 mod 時，只接受英文 256 格字元表內已有的字元；中文字元會被丟棄（log 顯示 `Character not supported`）。
3. 遊戲本體已內建 `localization/wslocalization_traditionalchinese` 及 CJK 字型，只差在 KYBER 不會用繁中啟動。

PoC 做法（本機自用）：

- 將 KYBER Launcher 的 `rust_lib.dll` 內 `EAGameLocale` 的值由 `en_US` 改為 `zh_TW`（5 bytes，offset `0x96be28`；對應 KYBER Launcher `2.0.0-beta10.3-#1` / SHA-256 `c5426f738a4e41f4a3699df19571c351b1f0eb11e3e32d0894102f5aeaaba841`）。
- 翻譯 mod 改用 `localization/wslocalization_traditionalchinese` 資源名稱，讓 KYBER 把字串合併進繁中資料庫。
- 連 Battlefront Plus 伺服器時，要把翻譯 mod 放入只含此 mod 的 **cosmetic collection**；在伺服器詳情的 cosmetics 下拉選單選取它，KYBER 便會同時載入伺服器的 75 個 BF+ mods 與翻譯 mod。

## 安裝 / 使用

### 1. KYBER 語言 PoC（只限本機）

```powershell
# 先關閉 KYBER Launcher；會備份原檔到 backup/kyber/rust_lib.dll.orig
python tools/patch_kyber_locale.py apply

# 還原
python tools/patch_kyber_locale.py restore
```

注意：

- 修改 KYBER 本體屬 PoC；KYBER 更新可能覆蓋 `rust_lib.dll`，到時要重新套用或重新分析 offset。
- 請不要公開散布修改後的 KYBER 二進位檔；本 repo 只提供 5-byte patch 腳本，不包含任何 KYBER 檔案。
- 朋友如要使用，亦需要用同一方式處理其 KYBER；或只作本機測試翻譯。

### 2. 安裝翻譯 mod

1. 將 `dist/BFPlus-zhTW.fbmod` 複製到 KYBER 的 Mods 目錄（例如 `%APPDATA%\ArmchairDevelopers\Kyber\Mods` 或你自訂的位置）。
2. 開啟 KYBER Launcher → **MODS** → 建立新 Collection，只加入 *Battlefront Plus - Traditional Chinese (TW) Translation*，儲存。
3. 在 **HOME** 打開 Battlefront Plus 伺服器詳情，於 cosmetics collection 下拉選單選擇上述 collection。
4. 按 **PLAY** 加入伺服器，KYBER 應載入 **76 個 mods**（BF+ 75 + 翻譯 1）。

### 3. 驗證

- 進入英雄／兵種的「自訂 / 選擇卡片」或「武器自訂」畫面，BF+ 新增的卡片名稱、技能名稱、武器描述應顯示繁體中文。
- 若字串變成 `ID_...` 或空白，通常是翻譯 mod 未載入（Kyber 只載入伺服器的 75 個 mods），請確認 cosmetics collection 已選取並重新加入伺服器。

## 重新生成

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 1) 從 KYBER Mods 目錄的 BF+ fbmods 抽取英文字串（需要 fbcollection JSON）
.\.venv\Scripts\python.exe tools\fbcollection_info.py `
  "<KyberMods>\battlefront-plus-11102a-rnuhzfcw\Battlefront Plus.fbcollection" collection.json
.\.venv\Scripts\python.exe tools\extract_strings.py "<KyberMods>\battlefront-plus-11102a-rnuhzfcw" collection.json data\strings_en.json

# 2) 機器翻譯（可續跑快取；需要網絡）
.\.venv\Scripts\python.exe tools\mt_translate2.py

# 3) 術語後處理
.\.venv\Scripts\python.exe tools\postprocess_zh.py

# 4) 打包 fbmod（目標為繁中資料庫）
.\.venv\Scripts\python.exe tools\build_fbmod.py data\strings_zh.json dist\BFPlus-zhTW.fbmod `
  --loc-name localization/wslocalization_traditionalchinese `
  --title "Battlefront Plus - Traditional Chinese (TW) Translation" `
  --author "local" --version 0.1.0
```

> 如要產生英文 client 用的版本（在沒有繁中 PoC 的環境，目前 KYBER 會丟棄中文字元）可把 `--loc-name` 改回 `localization/wslocalization_english`；僅供研究。

## 檔案結構

- `tools/fbmod_lib.py`、`fbmod_list.py`：Frosty `.fbmod` v1–v5 讀取（zstd chunk 解壓、資源表解析）
- `tools/extract_strings.py`、`fbcollection_info.py`：抽取 BF+ 翻譯字串（含 hash、來源 mod、覆蓋順序）
- `tools/mt_translate2.py`：並行機器翻譯（zh-TW）
- `tools/postprocess_zh.py`：術語表／條件式修正、佔位符檢查、輸出 `data/strings_zh.json`
- `tools/build_fbmod.py`：打包 Kyber/Frosty `FsLocalizationPlugin` 格式 `.fbmod`
- `tools/patch_kyber_locale.py`：KYBER `rust_lib.dll` 的 `EAGameLocale` 5-byte PoC patch
- `tools/analyze_rustlib.py`、`parse_vanilla_kb.py`：PoC 分析用（PE 字串交叉引用、`VanillaBundleAggregation.kb` 資源索引）
- `data/`：`strings_en.json`、`zh_mt.json`、`strings_zh.json`
- `dist/BFPlus-zhTW.fbmod`：成品

## 已知限制 / TODO

- 翻譯為機器翻譯初稿 + 自動術語修正，未經人手校對；部分 Star Wars 專有名詞、語氣、技能名稱可能不準確。
- `postprocess_zh.py` 的 `GLOBAL` / `COND` / `OVERRIDE` 可繼續擴充術語表。
- 極少數字串有數字或格式差異（例如數字被翻成中文數字、武器數值列表格式），已手動修正明顯錯誤；其餘屬可接受的直譯差異。
- 依賴 KYBER 內部行為的 PoC（`EAGameLocale`、cosmetic collection 合併、繁中字元表 shift encoding）；KYBER 更新可能改動 offset 或行為。
- 不包含任何 Battlefront Plus、KYBER、Star Wars 遊戲原始檔案。

## Credits

- **Battlefront Plus Team** — Battlefront Plus 及其所有字串／內容
- **Armchair Developers** — KYBER、Maxima 及 ModLoader（GPLv3）
- **CadeEvs / FrostyToolsuite** — Frosty `.fbmod` 格式參考
- 翻譯初稿：Google Translate via `translate.googleapis.com`；術語與整合：本專案

Star Wars 及相關名稱由 Lucasfilm Ltd. / Disney 持有；本專案僅供社群非商業用途。
