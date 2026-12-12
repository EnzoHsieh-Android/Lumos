severity: clean

**①提示注入:已看,無。**
- 證據包的外來字串有規則代號、檔名、driver 名、題目編號和來源狀態說明。
- 這些字串進派工詞前都過 `_lens_evidence_name`,也就是 `_lens_author_name_show`。
  - 框線字元、反引號、反斜線和單角引號會被跳脫。
  - 隱形字和控制字元會轉成看得見的 `\uXXXX`。
  - 超出長度會截斷。
- 每一段外來內容都包在 `_frame_injected` 裡,框內偽造的框線整行會被拆掉。
- 指示句(`_LENS_EVIDENCE_HEAD`、`_LENS_EVIDENCE_MUST`、`_LENS_EVIDENCE_OTHER`)是寫死的,放在框外。
- 整段文字最後再過 `_lens_visible`。
- 編號只有符合 `E[0-9a-f]{12}(-[0-9]{1,6})?` 的 `fullmatch` 才照印,不合的當外來字串過名字出口。
- `line` 和 `omitted` 只在確實是整數(非 bool)時才照印,不是就走名字出口或不印。
- 讀不到證據包時,附的只有固定原因句,不帶外來字串。
- 證據包的內容欄位只有規則代號、檔名、行號、編號,程式片段與工具訊息不收,所以沒有自由文字通道。

**②讀寫與執行越界:已看,無。**
- `--evidence` 讀檔路徑:
  - `_review_reports_segs_ok(strict=True)` 只收 `governance/review-reports/` 底下的路徑。它擋空段、`.`、`..`、反斜線、NUL 和 `.git` 段,絕對路徑切出的空首段也會被擋。
  - `_repo_file_lstat_why` 經 `_repo_walk_lstat` 逐段 lstat,上層符號連結會被擋,最終檔必須是一般檔,另有 `resolve().relative_to(root)` 把關。
  - `_read_nofollow_capped` 用 `O_NOFOLLOW` 開檔,讀 cap 加一位元組判超長。
  - 讀完之後還要比對 sha256、`format`,以及檔頭 base/head 是否等於這次範圍兩端的完整提交編號。貼錯輪的證據包拿不到證據包段。
- 掛鉤傳值:
  - 掛鉤用 `argv.append("--evidence=" + ev)`,整個值是一個參數元素,不會被當成選項,也沒有 `shell=True`。
  - 含 NUL 或孤立代理字元的值不傳。
  - 舊版 lumos 不認旗標時,用 `i != ev_at` 只拿掉那一個元素重叫。
- `--out` 寫檔:
  - 用 `_spec_freeze_out_path`(逐段 lstat、必須在 `governance/review-reports/` 底下、不准 `.git`、不准符號連結)。
  - 已存在而不是一般檔時先擋。
  - 內容不同拒絕覆蓋。
  - 原子寫入,另有 `resolve().relative_to(root)` 二次確認。
  - 印出的刪檔提示用 `shlex.quote`。
- 密鑰與信箱:
  - 新增程式、測試與文件裡沒有真實可用的密鑰或信箱(我 grep 過 AKIA、ghp_、sk-、BEGIN PRIVATE、信箱樣式,測試檔沒有 `shell=True` 或 `os.system`)。
  - 計劃與技能文件裡的 `curl`、`eval`、`bash -c` 沒有命中。
- 安裝腳本不在這個範圍內。
- `evidence-pack` 會呼叫既有的 `_lint_new_verdict`,這會執行專案自己宣告的 lint 命令,和既有的 pre-push 閘是同一條路徑。這一輪沒有新增執行不可信位置檔案的路徑,所以不報。

**③非刻意、一步就能繞過的守衛:已看,無。**
- 中斷:按一次 Ctrl-C 會收掉檢查工具與暫存、不寫檔、rc130;第二次才強制結束。
- 檔名帶空白或中文:讀端 `path` 用 `rpartition("#")` 取出,不依賴空白切詞;掛鉤值取到行尾再去頭尾空白。
- 舊版 lumos:拿掉旗標重叫,圖譜段不會丟。
- 開關 `evidence_pack.gate`:設定檔是符號連結、壞掉或值看不懂時,會警告並用預設 on。
- 沒找到攻擊路徑四件(誰、從哪、送什麼、拿到什麼)填得出來的非刻意繞過。

**本輪特別看的四項:**
- 注入框與控制字元:同上,無洞。
- `--evidence` 讀檔限制:同上,符號連結、`..`、repo 外、大小都有擋。
- 掛鉤傳參:單一元素、無 shell。
- `--out` 寫檔限制:同上,無洞。

**看過的檔(凍結 patch 裡每支):**
- `ARCHITECTURE.md`
- `docs/lumos-toolchain-knowledge/Issues/證據包截斷多刪與測試缺口.md`
- `docs/lumos-toolchain-knowledge/Projects/證據包產生與派工注入_計劃.md`
- `docs/lumos-toolchain-knowledge/Systems/codex-harness.md`
- `docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md`
- `docs/lumos-toolchain-knowledge/Systems/證據包.md`
- `scripts/hooks/claude/dispatch-lens-hook.py`
- `scripts/lumos`:所有 hunk,含 `_lint_new_tools` 的登記表小改、`cmd_dispatch_lens` 外層、`_lens_evidence_*`、`cmd_evidence_pack` 系列、`_repo_file_lstat_why`、`_read_nofollow_capped`、`_review_reports_segs_ok`、`_situation_rule_signals` 與 argparse
- `scripts/test_lumos.py`:只掃命令拼接與憑證樣式
- `skills/lumos-code-loop/SKILL.md`
- `skills/lumos-design-loop/templates.md`
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`
- `skills/lumos-project-notes/reference.md`

圖譜鏡頭裡「這次新增的殘留」那段算不出來,我自己翻過 diff:這次沒有動 `governance/residual-index.json` 或 `docs/.governance-log.jsonl`,所以沒有需要回答的殘留問答。

最高嚴重度:clean
