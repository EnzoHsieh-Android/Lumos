severity: major

我只讀、沒改 repo。實驗放在席位暫存目錄,已用編排者給的字面指令刪掉。

**F1. 範圍 6 的「`--worktree` 模式」收尾機制,對 base..head 這種已提交範圍用不上;`--diff` 模式的 SIGTERM 收尾只蓋到一半**
severity: major
blocking: 是——實作者照字面做會選到跑不了這個工作的模式,S6 的資源保證沒有依據。
1. spec 位置:〈範圍〉6 第二個子項、〈驗收條款〉S6、〈實務隱患〉資源。
   引句:「證據包產生時**自己呼叫新增告警閘的判定**(`_lint_new_verdict`,用 `--worktree` 那種模式」
2. 問題:
   - 輸入是已提交的 `<base>..<head>`,證據包要呼叫 `_lint_new_verdict(..., worktree=True)`。
   - 這條路只比「工作樹對 HEAD、這回合碰過且還沒提交的檔」,收的是 `since` 而不是範圍。範圍裡的改動都提交了,所以直接回 `no-files`「這一回合沒有碰過、還沒提交的程式碼檔」。
   - 它的自動執行白名單只放 `ast-grep scan`,Semgrep、dotnet 之類的命令一律進 `wt_rejected`。
   - 所以 spec 預期的 Semgrep 路線在這個模式下跑不出任何東西。
3. 真正吃範圍的是 diff 模式(`_lint_new_tools`),它的 SIGTERM 收尾不一致:
   - 它建 `.lumos/lintbase-*` 目錄,只靠 `finally: shutil.rmtree` 清。
   - 它不會把目錄登記進 `_LINT_WT_REG["work"]`(只有 wt 判定在 `scripts/lumos:46885` 登記)。
   - 主程式只在 `_lint_wt_begin` 裝 SIGTERM 處理器,diff 模式沒人裝。
   - 宣告在 `.lumos/lint.json` 的檔案命令走 `_lint_spawn`,在自己的 session 跑。SIGTERM 預設直接殺 Python,工具程序群組變孤兒,`lintbase-*` 留到 `_lint_new_clean_stale` 的一天後清掃。
   - 宣告在 `.lumos/lint-project.json` 的整專案命令,有 `_situation_rule_signals` 把 SIGTERM 轉成中斷,會收程序群組與隔離工作樹。
   - spec 兩個檔都收,S6 只寫「宣告一條會睡 60 秒的命令」,沒說用哪個檔,所以測試選哪個,過不過就跟著變。
4. 最壞時序:evidence-pack 放背景跑到一半,對話逾時送 SIGTERM。走 `lint.json` 的掃描工具繼續跑完預算,還留下暫存目錄。
5. 佐證:
   - file: `scripts/lumos:46859`(wt 判定回 no-files)
   - file: `scripts/lumos:46490`(白名單只認 ast-grep)
   - file: `scripts/lumos:48879`(diff 模式的 mkdtemp,沒登記進 `_LINT_WT_REG`)
   - file: `scripts/lumos:49141`(只有整專案路徑有訊號處理)
   - file: `scripts/lumos:46598`(`_lint_wt_begin` 才裝處理器)

**F2. 圖譜段上限「改成 MAX 減證據包段」,在鏡頭快取命中時會把必答題截掉,與 S10 衝突**
severity: major
blocking: 是——S10 在多席同範圍派工(常態)的快取命中路徑上達不成,而 spec 又規定快取結構不動。
1. spec 位置:〈範圍〉2、S10。
   引句:「圖譜段照舊用 `_lens_text_cap` 的尾端保留,必答題不被截」
2. 問題:
   - 現況是冷路徑在 `scripts/lumos:78479` 用 `_lens_text_cap(_text, tail=_asks)` 組好整段,必答題當 `tail` 接在最後,再把整段寫進快取。
   - 快取裡只有已接好必答題的 `text`,沒有分開存的 `_asks`。
   - 快取命中路徑(`scripts/lumos:78346`)是 `_lens_text_cap(_lens_visible(cached["text"]))`,沒給 `tail`。
   - spec 要在輸出那一刻按證據包實際字數縮小圖譜段上限。快取命中時只能對這份已含必答題的文字再用較小的 cap 截,而截是從尾端截,恰好先切掉必答題。
   - spec 同時規定「鏡頭快取照舊只存圖譜段」,沒法同時滿足。
3. 最壞時序:同範圍派 6 席,第 1 席冷算,第 2 到 6 席命中快取。證據包越大,後面幾席越容易漏掉必答題。
4. 補充:`_lens_text_cap` 只管圖譜段(`scripts/lumos:78346` 與 `:78479`)。角色段、目標架構段由 `_lens_emit_with_extra` 另外附在後面,不受 `_LENS_TEXT_MAX` 限制,所以「整段總量不超過 `_LENS_TEXT_MAX`」只對證據包加圖譜這兩段成立。
5. 佐證:
   - file: `scripts/lumos:78346`(命中路徑重截,沒帶 tail)
   - file: `scripts/lumos:78479`(冷路徑才把必答題當 tail)
   - file: `scripts/lumos:78187`(角色段、目標架構段在 cap 之外附加)

**F3. 派工掛鉤完全沒有 `LUMOS-EVIDENCE:` 的接線,圖譜那段失敗時證據包也會一起丟**
severity: major
blocking: 是——spec 的驗收全寫在 CLI 層,真實 PreToolUse 路徑一筆證據都附不上,測試卻全綠。
1. spec 位置:〈範圍〉2、S7、S8。
   引句:「派工詞有 `LUMOS-EVIDENCE:` 那一行時,`lumos dispatch-lens` 讀那份檔、比對 sha256,把證據包段排在最前」
2. 問題:
   - `lumos dispatch-lens` 看不到派工詞,派工詞由掛鉤讀。
   - 掛鉤只認 `LUMOS-IMPACT` 與 `LUMOS-SPEC`,兩者都沒有就直接 `return 0`,不會把證據路徑傳給 CLI。
   - spec 沒提要改掛鉤、加旗標,也沒提新掛鉤配舊 lumos 的相容重叫(目前 `_opt_flags` 只列兩個旗標)。
   - 掛鉤的失敗分支(逾時 rc5、rc≠0、鎖狀態未知)只從 JSON 取 `role_text`、`arch_text`(`_extra_text`);圖譜文字為空時更是直接不注入。證據包放進哪個 JSON 欄位 spec 沒定,實作者照 `_lens_emit_with_extra` 的 parts 做,失敗分支就讀不到。
3. 最壞時序:鏡頭冷快取、6 席同時派工(多席互卡逾時),被逾時的那幾席拿不到證據包,同一輪各席看到的審材不一致,「同一輪所有席讀同一份」不成立。
4. 佐證:
   - file: `scripts/hooks/claude/dispatch-lens-hook.py:29`(`MARKER_RE`)
   - file: `scripts/hooks/claude/dispatch-lens-hook.py:30`(`SPEC_RE`)
   - file: `scripts/hooks/claude/dispatch-lens-hook.py:386`(`_extra_text` 只認兩個欄位)
   - file: `scripts/hooks/claude/dispatch-lens-hook.py:644`(`text` 為空不注入)
   - file: `scripts/hooks/claude/dispatch-lens-hook.py:620`(逾時分支只附 `_extra`)

**F4. 呼叫 `lumos secret-scan` 的副作用沒處理:每跑一次就寫治理帳,重跑與併發會累積重複事件**
severity: major
blocking: 是——spec 把 secret-scan 當唯讀資料來源,實際每次呼叫都有寫帳副作用,實作者得自己決定怎麼避開。
1. spec 位置:〈範圍〉6 第一個子項、S20、S21。
   引句:「密鑰掃描**沿用** `lumos secret-scan`」
2. 問題:
   - 我讀的是本機分支 `csharp-sec-b` 的實作(該計劃自己也註明它還沒進主線)。
   - `cmd_secret_scan` 每次呼叫都會寫治理帳:乾淨寫 `passed`、沒檢查寫 `skipped`、有命中寫 `blocked`、沒掃寫 `not-scanned`,後兩種帶 `hard=True`。進本機帳的只有 `skipped` 與 `passed`,其餘進被 git 追蹤的 `docs/.governance-log.jsonl`。
   - spec 沒寫「證據包呼叫時不寫帳」,也沒寫命中時 rc1 要當資料而不是失敗。
   - 兩個會談同範圍同時跑 evidence-pack、或第一次被 SIGTERM 後重跑,會各寫一份 `blocked hard` 事件,`gov --stats` 的「閘的動作」就灌水。
   - 追蹤中的帳被改動,會讓 `git status` 在凍結提交前變髒。
   - 對照:lint 那邊的 `_lint_new_verdict` 明寫「這裡不寫帳」,secret-scan 沒有同款保證。
3. 佐證(csharp-sec-b 分支,只讀 `git show`):
   - file: `scripts/lumos:60839`(`_ss_record`)
   - file: `scripts/lumos:60849`(`_ss_record_passed`)
   - file: `scripts/lumos:60859`(`_ss_not_scanned`)
   - 實作在 secret-scan 的 `--diff` 手動模式,不是 evidence-pack 專用函式。

**F5. `--out` 衝突檢查的時點與重建語意沒定,併發與重跑會讓印出的 sha 失效**
severity: minor
blocking: 否——最壞結果是派工詞顯示「證據包沒附上」(fail-safe),沒有安全後果。
1. spec 位置:〈範圍〉1、S1、S4。
   引句:「檔已存在而且內容不同就拒絕(同 spec-freeze)」
   引句:「當同一個 `<base>..<head>` 在輸入不變下連跑兩次 `lumos evidence-pack`,證據包應除產生時間外逐位元相同」
2. 問題:
   - spec-freeze 的 `_spec_freeze_out_ok` 在寫檔前就拿到整份資料,「位元組相同才算重建同一份」才成立。
   - 證據包的內容要掃描幾分鐘後才知道,而且內含產生時間,所以「重建同一份」的分支永遠走不到。對已存在的檔重跑一律被拒,spec 沒說這時怎麼辦。
   - 檢查放在掃描前還是寫檔前,spec 沒寫。放寫檔前,兩個會談同一個 `--out` 都通過檢查,各掃幾分鐘。
   - `_write_bytes_atomic` 用 `os.replace`,後寫的靜默覆蓋先寫的,先寫那席印出的 `LUMOS-EVIDENCE: 路徑#sha` 就跟檔對不上。
   - 被 SIGKILL 時只會留下 `*.tmp-wlf` 殘檔在卷證目錄(`_write_bytes_atomic` 只在 `BaseException` 時刪),若編排者整個目錄加進提交就會被帶進去。
3. 佐證:
   - file: `scripts/lumos:79349`(`_spec_freeze_out_ok`)
   - file: `scripts/lumos:35041`(`_write_bytes_atomic`)

**F6. 證據包與新帳欄位都沒有大小上限,又會進被追蹤的追加式帳**
severity: minor
blocking: 否——只有極端輸入才造成實際問題。
1. spec 位置:〈範圍〉3、〈範圍〉4、S17。
   引句:「一行 `誤報:` 可列多個編號(逗號分隔、共用一句理由),免得上千筆要寫上千行」
2. 問題:
   - 「最多列 50 筆」只管派工詞顯示。`false_positives` 照 S17「每個編號各記一筆」,一行 `誤報:` 列幾千個編號,就寫成同一筆 canary 帳列上幾千個物件。
   - `docs/.canary-log.jsonl`(約 9MB)與 `docs/.governance-log.jsonl`(約 24MB)都是被追蹤的追加式檔案,寫錯改不回來;`basis_items` 也是逐條記,沒有上限。
   - 證據包本身不限筆數:大改動的新增告警有幾千筆、每筆 11 行切片,檔案會有幾 MB。這個檔會進 repo,而且每次派工(每席)都讀整份加 sha256。
   - `LUMOS-SPEC` 有 1MB 上限、逐段 lstat、`O_NOFOLLOW`(`scripts/lumos:78509`、`:79464` 附近);spec 對 `LUMOS-EVIDENCE:` 的路徑形狀、符號連結、大小上限、特殊檔(例如 FIFO)都沒寫。
3. 佐證:
   - file: `scripts/lumos:21581`(canary 帳寫入只做讀回自驗,沒有單筆大小限制)
   - file: `scripts/lumos:78509`(`_LENS_SPEC_MAX_BYTES`)

**F7. `gov --stats` 的投影沒有 tokens、false_positives、basis_items;去重鍵在沒報告 sha 的列會把不同輪併成一筆**
severity: minor
blocking: 否——實作時寫測試就會發現,但 spec 沒寫,實作者要自己補,且去重鍵會算錯。
1. spec 位置:〈範圍〉5、S19、S24。
   引句:「當跑 `lumos gov --stats`,lumos 應以 `_REVIEW_BASIS_SINCE` 分前後各 90 天兩段印每席 token 中位數與折入數」
2. 問題:
   - `gov --stats` 吃的是 `cmd_gov` 內 canary 帳的 mapper 投影,投影只留 `findings_set`、`folded_set`、`report_sha256`、`finding_seats` 等欄位,沒有 `tokens`。
   - 〈範圍〉3 只說三個欄位登記進 `_GOV_FIELD_TYPES`、〈範圍〉4 說 `false_positives` 也登記。型別表和 mapper 是兩回事:不改 mapper,全部格子都印「—」,S24 也撈不到誤報筆數。
   - 去重沿用 `_review_yield_round` 的 `(auditor, report_sha256)`。那支是在同一輪內用,spec 的 S5 卻要跨輪用。沒帶 `--report` 的列 `report_sha256` 是 `None`,同席名在不同迴圈的兩筆會被當同一筆去掉,中位數算錯。
3. 佐證:
   - file: `scripts/lumos:19863`(canary mapper,沒有 tokens)
   - file: `scripts/lumos:20370`(去重鍵 `(auditor, report_sha256)`)

**逐節與固定席結論**
- 白話、為什麼、依據來源、回退、不做、舊否決比對:已讀,無 finding。
- 〈範圍〉4 與 7 的邏輯本身:已讀,無 finding。問題在 F6、F7 的實作面。
- 〈範圍〉1 的範圍檢查退出碼:已查,和 `dispatch-lens` 一致。`empty_range` 回 2,`base_not_mainline` 與 `no_mainline` 回 4。
- 〈範圍〉5 的 `LUMOS_REVIEW_BASIS_SINCE`:已查,測試總檔以 `setdefault` 把 `LUMOS_FINDING_SEAT_SINCE` 推到 9999 年,比照做得通,無 finding。
- 內部交叉引用:已核對,`S1` 到 `S24`、`d1` 到 `d7`、〈範圍〉6 都存在。
- 實務隱患逐類:
  - 對外送出:密鑰不附切片、新增告警只收規則碼與位置,站得住。
  - 正式環境不可逆:追加式帳的欄位沒上限,見 F6。
  - 自我治理:RETIRE-IF 看 token 與折入數,但 F7 說明 token 目前拿不到。
  - 金流:無,這份只改審查流程。
  - 資源:站不住,見 F1 與 F4。
- 固定席節點:
  - `hook逾時預算`:不影響。證據包讀檔不跑掃描,但 F3 的掛鉤接線要改,改動仍在 60 秒預算內。
  - `Issues/hook卸載殘留註冊`:不影響。spec 不新增掛鉤註冊,F3 只改既有掛鉤的比對式。
  - `lumos-cli-lifecycle` 的 re-inject 合約:不影響。spec 不碰 CLAUDE.md 注入。
  - `canary-audit` 的「回報成功即已落盤」合約:不影響。`--evidence` 檔不存在時在寫帳前回 2,落盤讀回自驗不變,`second` 紀錄也不碰。
  - `design-loop` 的處置閘第五步:不影響。d6 明寫處置閘不改。
  - `bound-tests-gate` 的合約:不影響。spec 不動綁定測試閘。
  - `codex-harness`、`csharp規則包`:不影響。

總結:最嚴重等級 major,blocking 共 4 條
