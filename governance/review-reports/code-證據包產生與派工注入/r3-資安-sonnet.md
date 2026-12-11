severity: clean

整份凍結 patch 我都看過,沒有找到能被利用的洞,也沒有要報的 minor。判斷依據有兩部分:讀完整份 patch 和被它呼叫的現有函式,另外在臨時 clone 實跑了幾組輸入。

## 三類逐類

**① 提示注入:已看,無。**
- 證據包裡的外來字串(規則代號、檔名、driver 名、狀態、說明、題目編號)進派工詞前,都過 `_lens_author_name_show`。這個出口把換行、控制字元、行段分隔、隱形字、框線字元、單角引號、反斜線、反引號都跳脫成看得見的寫法。
- 這些外來字串全部放在 `_frame_injected` 的注入框內。「逐條必答」之類的指示句是工具寫死的字,放在框外。
- 編號欄用 `fullmatch` 對 `E[0-9a-f]{12}(-[0-9]{1,6})?`,多帶一個換行就不過,不過的走名字出口。行號只有真整數(排除 bool)才原樣印。
- 我手做了一份惡意證據包重現:
  - 欄位含 `\n`、整行偽造的「參考資料結束」框尾、`\r\n`、U+2028、U+2067、U+E0041、巢狀物件、bool、非字串的 `state`。
  - 派工詞裡的換行都變成 `\u000a`,框線變成 `\u2500`,控制字元全轉成看得見的字,且全落在框內。
  - 型別怪異的檔會落到 `internal` 並只附一行固定說明,圖譜段照常,fail-safe。
- 同形的別種線字(例如 `━`)不會被擋。但它們都在框內、名字被引號包住,屬使用者已裁定的「能寫筆記的人本來就能寫看得見的注入句」,不另報。

**② 讀寫與執行越界:已看,無。**
- 讀端 `--evidence` 的防線依序是:
  - `_review_reports_segs_ok(strict=True)` 擋空段、`.`、`..`、反斜線、NUL、`.git`(大小寫不拘)、卷證目錄以外。
  - `_repo_file_lstat_why` 逐段 lstat,擋符號連結、非一般檔、resolve 後逃出 repo。
  - `_read_nofollow_capped` 用 O_NOFOLLOW 開檔,讀上限加一位元組判超長。
  - 最後核對 sha256、格式版本、base 與 head 兩端。
- 沒有 `#<64 碼 sha256>` 就直接 `sha_mismatch`。sha 來自派工詞,沒辦法靠把檔放進 repo 來繞。
- 寫端 `--out` 走 `_spec_freeze_out_path` 加 `_spec_freeze_out_ok` 加原子寫入。我實跑了四種逃逸寫法(`../../.git/hooks/pre-push`、`x/../../../evil.json`、`.git` 段、`a.json/../../..`),全部回 `out_outside_repo`。
- 範圍參數我試了 `HEAD~5..--output=/tmp/...`,回 `git_failed`,沒有被當選項執行、也沒有寫檔。
- 掛鉤把值包成單一個 `--evidence=<值>` 參數,走 `subprocess.run` 的 list 形式,沒有 shell 插值,值不會被 argparse 當成另一個選項。NUL 與孤立代理字元不傳。舊版 lumos 退回重叫時只剔除那一個元素。
- 新增的 `_LINT_WT_REG["work"]` 登記只會讓中斷時刪掉自己 `mkdtemp` 出來的 `.lumos/lintbase-*`,不碰別的路徑。
- 沒有新寫進程式或測試的密鑰、信箱、下載網址。我 grep 過 `AKIA`、`ghp_`、`sk-`、`BEGIN ... PRIVATE`、`shell=True`、`os.system`、`curl`、`LUMOS_SKIP`、`PYTHONPATH`,全部沒有命中。測試檔裡的子程序都是 list 形式,殺程序群組的 pgid 來自測試自己的假檢查工具寫的檔。

**③ 非刻意、一步就能繞過的守衛:已看,無。**
- 證據包讀不到、版本錯、範圍錯,都是附一行說明、派工照常,不是靜默放行。
- 貼了上一輪的標記行會被 `range_mismatch` 擋下。
- `evidence_pack.gate=off` 時整段不印任何證據包字樣,是文件寫明的開關,不是守衛被意外走過。
- 按 Ctrl-C 的收尾這輪有測試覆蓋(SIGTERM、SIGINT、SIGHUP 各一個、雙 SIGTERM 一個)。
- 檔名帶空白或中文在掛鉤與讀端都有測試(路徑 `a b/…`、`證據迴圈/…`)。

特別看的四項都已逐項過了:注入框與控制字元、`--evidence` 讀檔限制、掛鉤傳參、`--out` 寫檔限制,結論如上。

## 沒有 finding

沒有 finding,所以沒有攻擊路徑與重現指令要附。我實跑的內容如下,臨時目錄已用字面指令 `rm -rf` 刪掉:
- 產生真的證據包,再造惡意證據包呼叫 `_dispatch_lens_evidence`,結果如上。
- 四種 `--out` 逃逸與範圍參數注入。

我沒有跑整個 `dispatch-lens` 圖譜段,因為在這台機器上它超過兩分鐘,所以改直接呼叫證據包段的函式。

## 看過的檔(凍結 patch 裡每支)

- `ARCHITECTURE.md`
- `docs/lumos-toolchain-knowledge/Issues/證據包截斷多刪與測試缺口.md`
- `docs/lumos-toolchain-knowledge/Projects/證據包產生與派工注入_計劃.md`
- `docs/lumos-toolchain-knowledge/Systems/codex-harness.md`
- `docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md`
- `docs/lumos-toolchain-knowledge/Systems/證據包.md`
- `scripts/hooks/claude/dispatch-lens-hook.py`
- `scripts/lumos`(證據包產生與讀取、dispatch-lens 外層包裝、共用讀檔函式、signal 回呼、argparse 與分派。我另外讀了被呼叫的現有函式 `_lens_author_name_show`、`_frame_injected`、`_lens_visible`、`_repo_walk_lstat`、`_lint_wt_*`)
- `scripts/test_lumos.py`(新增的證據包測試段)
- `skills/lumos-code-loop/SKILL.md`
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`
- `skills/lumos-project-notes/reference.md`

圖譜鏡頭的固定席 8 篇我讀過。「新增殘留算不出來」那段我翻 diff 判斷:patch 沒有改 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,所以沒有新增殘留要逐條必答。

最高嚴重度:clean
