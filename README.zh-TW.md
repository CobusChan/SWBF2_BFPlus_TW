# Battlefront Plus 繁體中文（zh-TW）翻譯

[English README](README.md)

《星際大戰：戰場前線 II》（2017）**Battlefront Plus** 模組包的 **非官方繁體中文（台灣）翻譯包**，針對 **KYBER V2** 平台製作。

> ⚠️ 本專案為社群愛好者作品，與 Battlefront Plus 團隊及 Armchair Developers（KYBER／Maxima）沒有任何官方關聯。

---

## 專案進度

- 已從 Battlefront Plus **v11.1.2a**（75 個 `.fbmod`）抽取全部 **2,470 條**字串：`data/strings_en.json`。
- 已完成第一版繁中翻譯（機器翻譯初稿 + 術語修正，**尚未經人工逐條校對**）：
  - `data/zh_mt.json`：機器翻譯原始快取
  - `data/strings_zh.json`：套用術語修正後的最終翻譯（含 hash、英文原文、繁中譯文）
- 已打包成可安裝的 Frosty/Kyber mod：`dist/BFPlus-zhTW.fbmod`（約 130 KB）。
- 已完成 KYBER 語言 PoC：讓 KYBER 以 `EAGameLocale=zh_TW` 啟動遊戲，使遊戲原生的繁體中文介面與 CJK 字型正常顯示。

---

## 為什麼需要做 PoC？

1. KYBER V2 啟動遊戲時，會強制使用**英文 client**（`EAGameLocale=en_US`）。
2. KYBER 的 ModLoader 在合併翻譯 mod 時，只接受英文 256 格字元表中已存在的字元；中文字元會被直接捨棄，log 會出現 `Character not supported`。因此一般翻譯 mod 在 KYBER 上無法顯示中文。
3. 遊戲本體其實已內建 `localization/wslocalization_traditionalchinese`（繁體中文字串資料庫）及 CJK 字型，只差在 KYBER 不會以繁中語系啟動。

**PoC 的做法（本機自用）**：

- 將 KYBER Launcher 的 `rust_lib.dll` 中環境變數 `EAGameLocale` 的值由 `en_US` 改為 `zh_TW`（僅修改 5 個位元組，檔案位移 `0x96be28`）。對應版本為 KYBER Launcher `2.0.0-beta10.3-#1`（原始檔 SHA-256：`c5426f738a4e41f4a3699df19571c351b1f0eb11e3e32d0894102f5aeaaba841`）。
- 翻譯 mod 的資源名稱改用 `localization/wslocalization_traditionalchinese`，讓 KYBER 把字串合併進繁體中文資料庫。
- 連線到 Battlefront Plus 伺服器時，必須把翻譯 mod 放進一個**只包含這個 mod 的 cosmetic collection**；在伺服器詳情的 cosmetics 下拉選單中選取它，KYBER 就會同時載入伺服器的 75 個 BF+ mods 與這個翻譯 mod（共 76 個）。

---

## 安裝與使用

### 1. KYBER 語言 PoC（僅限本機）

```powershell
# 先關閉 KYBER Launcher；腳本會自動備份原檔到 backup/kyber/rust_lib.dll.orig
python tools/patch_kyber_locale.py apply

# 需要還原時
python tools/patch_kyber_locale.py restore
```

注意事項：

- 修改 KYBER 本體屬於 PoC 做法；KYBER 更新時可能會覆蓋 `rust_lib.dll`，屆時需要重新套用，或重新分析新的位移。
- 請勿公開散布修改後的 KYBER 二進位檔；本 repo 只提供 5-byte patch 腳本，不包含任何 KYBER 檔案。
- 如果你想讓朋友也能使用，朋友的 KYBER 也需要做相同處理；否則僅適合本機測試翻譯。

### 2. 安裝翻譯 mod

1. 將 `dist/BFPlus-zhTW.fbmod` 複製到 KYBER 的 Mods 目錄（預設例如 `%APPDATA%\ArmchairDevelopers\Kyber\Mods`，或你自訂的路徑）。
2. 開啟 KYBER Launcher → **MODS** → 建立一個新的 Collection，只加入 *Battlefront Plus - Traditional Chinese (TW) Translation*，然後儲存。
3. 在 **HOME** 打開 Battlefront Plus 伺服器的詳情頁，於 **cosmetic collection 下拉選單**中選擇剛才建立的 collection。
4. 按 **PLAY** 加入伺服器；KYBER 應載入 **76 個 mods**（BF+ 的 75 個 + 翻譯 1 個）。

### 3. 如何驗證

- 進入英雄／兵種的「自訂 / 選擇卡片」或「武器自訂」畫面，BF+ 新增的卡片名稱、技能名稱、武器描述應顯示繁體中文。
- 如果字串變成 `ID_...` 或空白，通常是翻譯 mod 沒有被載入（KYBER 只載入了伺服器指定的 75 個 mods）。請確認已在伺服器詳情頁選取正確的 cosmetic collection，然後重新加入伺服器。

---

## 重新生成翻譯與 mod

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 1) 從 KYBER Mods 目錄的 BF+ fbmods 抽取英文字串（需要先解析 fbcollection）
.\.venv\Scripts\python.exe tools\fbcollection_info.py `
  "<KyberMods>\battlefront-plus-11102a-rnuhzfcw\Battlefront Plus.fbcollection" collection.json
.\.venv\Scripts\python.exe tools\extract_strings.py "<KyberMods>\battlefront-plus-11102a-rnuhzfcw" collection.json data\strings_en.json

# 2) 機器翻譯（可續跑快取；需要網絡連線）
.\.venv\Scripts\python.exe tools\mt_translate2.py

# 3) 術語與格式後處理
.\.venv\Scripts\python.exe tools\postprocess_zh.py

# 4) 打包成 fbmod（目標為繁體中文資料庫）
.\.venv\Scripts\python.exe tools\build_fbmod.py data\strings_zh.json dist\BFPlus-zhTW.fbmod `
  --loc-name localization/wslocalization_traditionalchinese `
  --title "Battlefront Plus - Traditional Chinese (TW) Translation" `
  --author "local" --version 0.1.0
```

> 如要產生供英文 client 使用的版本（在沒有繁中 PoC 的環境中，KYBER 目前仍會丟棄中文字元），可把 `--loc-name` 改回 `localization/wslocalization_english`，僅供研究用途。

---

## 檔案結構

- `tools/fbmod_lib.py`、`tools/fbmod_list.py`：Frosty `.fbmod` v1–v5 讀取（zstd chunk 解壓、資源表解析）
- `tools/extract_strings.py`、`tools/fbcollection_info.py`：抽取 BF+ 翻譯字串（包含 hash、來源 mod、覆蓋順序）
- `tools/mt_translate2.py`：並行機器翻譯（英文 → 繁體中文）
- `tools/postprocess_zh.py`：術語表／條件式修正、佔位符檢查，輸出 `data/strings_zh.json`
- `tools/build_fbmod.py`：打包 KYBER／Frosty `FsLocalizationPlugin` 格式的 `.fbmod`
- `tools/patch_kyber_locale.py`：KYBER `rust_lib.dll` 的 `EAGameLocale` 5-byte PoC patch
- `tools/analyze_rustlib.py`、`tools/parse_vanilla_kb.py`：PoC 分析用（PE 字串交叉引用、`VanillaBundleAggregation.kb` 資源索引）
- `data/`：`strings_en.json`、`zh_mt.json`、`strings_zh.json`
- `dist/BFPlus-zhTW.fbmod`：成品

---

## 已知限制與待辦

- 翻譯為機器翻譯初稿加上自動術語修正，未經人工校對；部分星戰專有名詞、語氣及技能名稱可能不夠準確。
- 可繼續在 `tools/postprocess_zh.py` 的 `GLOBAL`、`COND`、`OVERRIDE` 擴充術語表，再重新執行後處理與打包。
- 極少數字串的數字或格式與原文有差異（例如數字被翻成中文數字、武器數值列表格式）；明顯錯誤已手動修正，其餘屬可接受的直譯差異。
- 本方案依賴 KYBER 的內部行為（`EAGameLocale`、cosmetic collection 合併、繁中字元表 shift encoding）；KYBER 更新後可能改動 offset 或行為而失效。
- 本 repo 不包含任何 Battlefront Plus、KYBER 或星際大戰遊戲的原始檔案。

---

## 致謝

- **Battlefront Plus Team**：Battlefront Plus 及其所有字串／內容
- **Armchair Developers**：KYBER、Maxima 及 ModLoader（GPLv3）
- **CadeEvs / FrostyToolsuite**：Frosty `.fbmod` 格式參考
- 翻譯初稿：Google Translate（`translate.googleapis.com`）；術語與整合：本專案

Star Wars 及相關名稱由 Lucasfilm Ltd.／Disney 持有；本專案僅供社群非商業用途。
