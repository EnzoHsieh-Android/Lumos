severity: clean

我是第 3 輪資安席,只看能被利用的洞。這一輪沒有交任何發現。鎖檔 `70b298…json.warming` 不存在,所以沒有可處理的鎖。

## 三類檢查

**① 提示注入:已看,無。**
- 我造了惡意名字,跑 `check`、`check --json`、`budget`、`budget --json`、`profile`。名字包括 ESC 序列(`\x1b[31m`、`\x1b[2J`、`\x1b]0;…\x07`)、換行、U+202E、U+2028、孤立代理字元、300 字長名,以及「擋下:假的」「提醒:x\n擋下:y」。表名、欄位名、不認得的鍵名、相關欄位名都試了。
- 純文字輸出裡,控制碼和換行全被換成空格(例如印出 `[31mRED`)。名字也截到 120 字,所以一個名字造不出獨立的假「擋下:」行。
- 發現的前綴「格式錯:」「提醒:」由程式依級別決定,不看外來名字。
- `--json` 輸出的外來字串都走 `_json_text_escaped`,控制碼和方向控制字元變成 `\uXXXX`。
- 端點鍵和結果檔路由只要有控制碼、看不見的字元或超過 120 字,就整類當格式錯,原文不印。`profile` 的 `method`、`route` 只來自驗過的端點鍵。
- 未標示的部分:鍵名或表名可以寫成 120 字以內、不換行的自然語言句子,輸出不會標明這是外來文字。這屬於專案已裁定放行的「外來文字回顯」,我沒有可利用的路徑,所以不報。

**② 讀寫與執行越界:已看,無。**
- 這段新程式沒有任何寫檔、`subprocess` 或 shell 插值的路徑。
- `--repo` 指到任意路徑時,檔案內容不會被回顯。
  - 假設檔是 `/etc/passwd` 的連結,或結果檔是 `/etc/hosts`,都只得到固定字串「不是合法的 JSON」。
  - 重複鍵錯誤只印清理過、截斷的鍵名,不印值。
  - 合法 JSON 裡的值(例如 `"SECRETVAL"`)不會出現在輸出,只有不認得的鍵名會被列出。
- 具名管道和目錄用非阻塞開檔,開檔後才判種類,不會卡住,擋下回 2。
- 連結會被跟隨,範圍是整個 `.lumos`。我把 `.lumos` 連到另一個資料夾,指令照讀。這是 `follow=True` 的設計,只能讀到 JSON 並印驗證結果,沒有繼續利用的路徑。
- 數字和深度炸彈都沒有印出 traceback。試過 `1e999999`、10 萬層 `[`、`1e15` 乘 999999999 秒。
- 新增的密鑰和信箱掃描:凍結 patch 裡的 `PGPASSWORD=pw`、`POSTGRES_PASSWORD=lab` 都是拋棄式容器的假密碼,一處連線字串已遮蔽。信箱只有測試用的 `u7@x.test`、`a@b.test` 和 Debian 套件維護者的公開信箱。
- 新程式、測試和技能檔裡沒有新的控制字元或不可見字元。測試檔裡原有的 U+202E 屬於既有測試用例。
- 新測試只用 `sys.executable` 加固定參數,在 `tempfile` 目錄內建立管道和連結,沒有外部網址或下載。

**③ 非刻意的守衛繞過:已看,無。**
- `.lumos/lint-waivers.json` 新增的四筆放行,key 是「規則加檔名加命中處程式碼片段」。它們分別對應兩處 C901(逐欄位平鋪的驗證)和兩處 DTZ011(用本機日期比對確認日期),只放行同樣片段。
- `governance/anchor-baseline.json` 只改了 `scripts/test_lumos.py` 的雜湊,另加簽章時間和備註。
- 我用 `git show d06de493:scripts/test_lumos.py | shasum -a 256` 算出 `c06338f1…6025`,與基準檔所寫相同。三支 hook 的雜湊也與基準一致。
- 這次範圍內沒有改任何 hook、CI 或安裝腳本(`scripts/` 只動了 `lumos` 和 `test_lumos.py`),所以不會執行不可信位置的檔案。

## 修補鏡頭三問

1. **修復效果的行為證據:** 我沒有量化原問題的效能,那歸資源席。資安面的行為我在修後版本(d06de493)上實跑確認:重複鍵、非 JSON、管道、`--window-seconds 0001` 的擋下都回 2,固定字串回應。修前版本我只取出,沒有逐項對跑,所以修前對照標未判定。
2. **修補處的正常、錯誤和相鄰路徑:** `--results` 是 check 與 profile 不認得的旗標,解析器回「擋下:不認得這幾個參數」。其餘路徑如上,都成立。
3. **新發現的修前修後結果:** 沒有新發現,不適用。

## 看過的檔

- **`scripts/` 本體:**
  - `scripts/lumos`:新指令整段(`_PA_FILE` 到 `_perf_assume_dispatch`),另有 `_secinv_json_loads`、`_json_text_escaped`、`_out_clean`、`_say_block`、`_regular_own_fd`、`_read_fd_capped`、`_path_special_chars`、`_lint_new_key` 和 argparse、HELP_WHEN 接線。
  - `scripts/test_lumos.py`:新增的 `perf_assume` 測試段,逐段掃命令、檔案操作與環境變數。
- **`skills/` 共 6 檔:** `skills/csharp-idioms/SKILL.md`、`skills/csharp-idioms/test-templates.md`、`skills/lumos-project-notes/commands/04-自檢與健康.md`、`skills/lumos-project-notes/commands/INDEX.md`、`skills/lumos-project-notes/reference.md`,另掃了 `skills/` 範圍內的下載與執行字串。
- **`docs/lumos-toolchain-knowledge/` 共 8 檔:**
  - Projects:`Macrobenchmark退步提醒_計劃`、`效能假設檔直接取數與校正_計劃`、`效能假設檔與查詢預算_計劃`。
  - Systems:`android-e2e-acceptance`、`csharp規則包`、`loop-retro`、`安全證據閘`、`效能假設檔`。
- **根目錄與設定:** `.lumos/lint-waivers.json`、`governance/anchor-baseline.json`、`ARCHITECTURE.md`。
- **帳本 3 檔:** `docs/.canary-log.jsonl`、`docs/.governance-log.jsonl`、`docs/.kill-log.jsonl`。
- **卷證目錄,用 grep 掃密鑰、信箱、控制字元與注入字串,未採用任何席報告結論:**
  - `governance/replay/效能假設檔與查詢預算/` 共 1 檔(`verdict.json`),內容有 10 萬行。
  - `governance/review-reports/效能假設檔與查詢預算/` 共 106 檔。
  - `governance/review-reports/code-效能假設檔第一階段/` 共 35 檔。這一目錄只在凍結 patch 的掃描中經過,沒有逐檔讀,也沒有開 r1、r2 開頭的席報告。

我跑指令用的 `lumos-after` 副本和試驗資料夾已刪除,只刪了 `/tmp/lumos-seat-work/code-效能假設檔第一階段/資安-sonnet` 這一層。

共 0 條,最高等級 clean。
