severity: minor

整份 patch 看過一遍。三類裡沒有能直接利用的洞,只有兩條推論性的縱深建議,都不擋。

**①提示注入:已看,無可利用的洞(另有 1 條推論 minor,見 F2)。**
- 證據包裡所有外來字串都走派工鏡頭的名字出口再包進注入框,出口是 `_lens_author_name_show`,外面再過 `_lens_visible`。這些字串是 source、rule、file、line、state、detail。
- 我在臨時目錄 clone 上,用 `importlib` 直接呼叫 `_lens_evidence_text`,餵入偽造框尾線、換行、U+2028、U+202E、U+2800、單角引號和斷開的 `─` 序列。輸出全被跳脫成 `\uXXXX`,框內沒有一行能偽裝成框外指示。
- id 欄用 `fullmatch` 比對 `E[0-9a-f]{12}(-N)?`,不符的也走名字出口。line 只有 int 才原樣印。`omitted` 只收 int 且排除 bool。
- 巨大整數 line 會讓 `str()` 丟 ValueError。外層的寬接 Exception 會轉成固定的 `internal` 說明,派工照常。

**②讀寫與執行越界:已看,無可利用的洞(另有 1 條推論 minor,見 F1)。**
- `--evidence` 讀檔限制齊全:
  - 路徑只收 `governance/review-reports/` 底下的相對路徑。
  - 拒絕絕對路徑、`.`、`..`、空段、`.git`(大小寫不拘)、反斜線和 NUL。
  - 逐段 `_repo_walk_lstat`,再 `resolve().relative_to`,以 `O_NOFOLLOW` 開檔,讀 1MB 加 1 位元組判超長。
  - 另外還要比對 sha256 和檔頭 base、head 跟派工範圍相同。
- 掛鉤傳值是 `--evidence=<值>` 單一 argv 元素,不是 `shell=True`,值不會被當成選項。含 NUL 或孤立代理字元的值不傳。舊版 lumos 重叫時,用 `i != ev_at` 按索引拿掉那個元素。
- `--out` 沿用 `_spec_freeze_out_path` 和 `_spec_freeze_out_ok`(只收卷證資料夾、擋捷徑和 `.git`、已存在且內容不同就拒絕),寫檔用原子寫入。刪檔提示用 `shlex.quote`。
- 新增程式和測試裡沒有新的密鑰或信箱。測試的 `fingerprint` 和 `generic-api-key` 是假資料。

**③非刻意繞過守衛:已看,無。**
- 殘留的 `LUMOS_SKIP_LINT_NEW=1`,或設定檔把新增告警閘關掉,會讓 `ran` 為空。證據包會如實記成 `not_checked`,附狀態 `off`,不會偽裝成「有檢查」。
- Ctrl-C 走 rc130 且不寫檔,第二次訊號才強制結束。
- 只有 `evidence_pack.gate=off` 是靜默整段不附。那是專案設定的刻意開關,要自己去改設定檔,屬範圍外。

### F1 證據包產生時會執行 repo 宣告的檢查命令(縱深,推論)
severity: minor
blocking: 否
引句:「rows, items = _evidence_pack_collect(root, rng)」
- 誰:能往 repo 放 `.lumos/lint-project.json` 或同類宣告的人。
- 從哪:使用者或 AI 在打開陌生 repo 後,於審查迴圈跑 `lumos evidence-pack`。
- 送什麼:一條惡意的檢查命令宣告。
- 拿到什麼:本機以使用者身分執行該命令。
- 為什麼只標推論:這跟 `pre-push` 閘和 `lint-new` 的既有行為相同,不是這次新增的洞,只是多了一個入口,連推送都不用就會跑。我沒有確認新增告警閘對命令來源有沒有信任錨定,所以沒有實證。
- file:line:`scripts/lumos` 的 `_evidence_pack_run`(patch 第 1100 行附近)。

### F2 掛鉤取第一條 `LUMOS-EVIDENCE:` 行,不分位置(縱深,推論)
severity: minor
blocking: 否
引句:「m = EVIDENCE_RE.match(line.strip())」
- 誰:能在派工詞前段塞入文字的外來內容,例如被引用的席報告或筆記。
- 從哪:派工詞中比真正標記行更前面的位置。
- 送什麼:一行偽造的 `LUMOS-EVIDENCE: <路徑>#<sha>`。
- 拿到什麼:掛鉤會改讀那一筆證據包。
- 為什麼只標推論:真正要讀成功,還得同時滿足三個條件:路徑在卷證資料夾內、sha256 對得上、檔頭 base 和 head 等於本次範圍。再加上 head 的提交包含該檔本身而成循環,所以我沒能構造出可行路徑。內容也仍然全在注入框裡。這跟既有的 `LUMOS-IMPACT` 和 `LUMOS-SPEC` 標記是同一個慣例。
- file:line:`scripts/hooks/claude/dispatch-lens-hook.py` 的 `find_evidence_marker`。

### 看過的檔(凍結 patch 的每支)
- `docs/lumos-toolchain-knowledge/Projects/證據包產生與派工注入_計劃.md`
- `docs/lumos-toolchain-knowledge/Systems/codex-harness.md`
- `docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md`
- `docs/lumos-toolchain-knowledge/Systems/證據包.md`
- `scripts/hooks/claude/dispatch-lens-hook.py`
- `scripts/lumos`(證據包與 dispatch-lens 讀端、中斷處理、CLI 接線、HELP_WHEN;新增告警閘登記表與強制結束回呼的小改動,以及 `_LINT_WT_REG` 借用的兩處,只看了片段)
- `scripts/test_lumos.py`(以 grep 掃憑證、shell、subprocess;其中的 subprocess 都是 `[sys.executable, GRAPHCTL, …]` 形式)

四篇筆記與計劃檔我只掃過,沒有逐行審。

最高嚴重度:minor(兩條都是推論、不擋)。臨時目錄已刪。
