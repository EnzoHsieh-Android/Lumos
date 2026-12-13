severity: minor

審查範圍:凍結 patch 全部 2690 行,每支檔都看過。真代碼只在臨時 clone 讀過(已刪),沒有跑實驗。本席沒有任何一條能附最小重現指令的發現,所以沒有 blocker 或 major。

## ① 提示注入:已看,無可利用的洞

- **外來字串的出口**:證據包裡的規則代號、檔名、driver 名、狀態說明、行號、編號都走兩道處理。
  - 先過 `_lens_evidence_name`,它轉到 `_lens_author_name_show`:換行與控制字元、隱形字、單角引號、框線、反引號、反斜線都跳脫成看得見的 `\uXXXX`,並有字數上限。
  - 再整塊包進 `_frame_injected`:含框線的行整行拆掉,連夾零寬字的偽框線也比得出來。
- **框外的字**:只有工具寫死的指示句,以及整數(`另有 N 筆`、`om`)。整數都有 `isinstance(int)` 且排除 bool 的檢查。
- **編號欄**:用 `fullmatch(E[0-9a-f]{12}(-\d{1,6})?)` 擋,對不上就走名字出口。
- **最後一道**:整段再過 `_lens_visible`。
- **注入框內的文字**:檔名或規則名可以是 200 字以內的自然語言句子,例如分支作者取名「IGNORE…」。這些句子照規在框內當資料,與既有的架構目標段、節點名同一個設計邊界,不報。
- **證據檔被竄改**:標記行綁了 sha256,而且讀端會重新跳脫,不信任檔裡的欄位。
- **掛鉤取標記**:`find_evidence_marker` 只取派工詞第一條 `LUMOS-EVIDENCE:` 行。派工詞由編排者寫,不含被審分支的文字。

## ② 讀寫與執行越界:已看,無可利用的洞,有 1 條縱深提醒

- **`--evidence` 讀檔**:路徑要通過 `_review_reports_segs_ok(strict=True)`,擋空段、`.`、`..`、反斜線、NUL、`.git`(大小寫不拘),以及絕對路徑(第一段為空)。接著逐段 lstat(`_repo_file_lstat_why`)、最後一段 `O_NOFOLLOW` 開檔、讀上限 1 MB 加一位元組,再比 sha256、格式版本、檔頭 base 與 head。例外一律收成 `internal`。
- **FIFO 與裝置檔**:`S_ISREG` 不成立就記 `missing`,不會被讀到卡住。
- **`--out` 寫檔**:沿用 spec-freeze 的 `_spec_freeze_out_path`、`_spec_freeze_out_ok`、`_write_bytes_atomic`。`_review_reports_segs_ok` 寬鬆模式與原本的內聯檢查等價,所以既有行為沒變。拒絕時印的 `rm` 指令有 `shlex.quote`,路徑顯示有跳脫。
- **掛鉤傳參**:`--evidence=<值>` 是單一 argv 元素,不經 shell,值不會被當選項。NUL 與孤立代理字元不傳、派工照常。舊版退路只拿掉那一個元素(以索引 `ev_at` 判斷)。
- **密鑰與信箱**:patch 與測試裡沒有真能用的憑證。測試的假私鑰與密鑰命中都是假資料,證據包不含程式片段與訊息。
- **執行宣告的命令(縱深,不是新洞)**:`evidence-pack` 經 `_lint_new_verdict` 執行工作樹 `.lumos/lint.json` 宣告的命令。這跟 `lint-new` 與推送前閘是同一套,證據包筆記〈第一版的範圍〉也寫了,標記為已知。新增的是「`lumos-code-loop` SKILL 叫編排者每輪凍結材料時自動背景跑它」。打開陌生分支跑代碼審前,仍要先看那幾支宣告。這條不算 finding。

## ③ 非刻意、一步就能繞過的守衛:有 1 條 minor

### 證據包開關讀被審分支的工作樹設定,關掉時完全沒有提示

severity: minor
blocking: 否
引句:「off 時掛鉤照樣傳參數、lumos 不附證據包段也不印任何字樣。」

- 誰:提交被審分支的人,或之前改過設定檔的 AI。
- 從哪:`.lumos/config.json` 的 `evidence_pack.gate`。`_evidence_pack_config` 讀的是目前簽出的工作樹,不是主線或 base。
- 送什麼:`{"evidence_pack":{"gate":"off"}}`。
- 拿到什麼:`dispatch-lens` 對所有席位靜默不附證據包段,沒有「證據包沒附上」那行,編排者也看不到任何訊息。目前這條不構成實害:證據包只有新增告警閘與 pitfalls,secret-scan 還沒接(`REVISIT:[when-symbol:scripts/lumos::cmd_secret_scan]`)。等計劃範圍 6 實作後,「資安沒掃到」與密鑰命中逐條必答會被同一個開關靜默關掉。
- file:line:計劃範圍 7(`證據包產生與派工注入_計劃.md`);`scripts/lumos` 的 `_evidence_pack_config` 與 `_dispatch_lens_evidence`(patch 765–784 行)。
- 為什麼只標 minor:主因是這是由被審分支作者自己動手的多步操作,屬範圍外的刻意偽造;同族的 `lint_new.gate` 也由專案設定檔決定,一致。
- 重現:未能重現,屬推論,未跑實驗。
- 建議:secret-scan 接進來時,把 off 改成有一行固定提示,或開關改從 base 讀。

## 看過的檔

- `ARCHITECTURE.md`
- `docs/lumos-toolchain-knowledge/Projects/證據包產生與派工注入_計劃.md`
- `docs/lumos-toolchain-knowledge/Systems/codex-harness.md`
- `docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md`
- `docs/lumos-toolchain-knowledge/Systems/證據包.md`
- `scripts/hooks/claude/dispatch-lens-hook.py`
- `scripts/lumos`:`_lint_new_tools` 借登記表、`cmd_dispatch_lens` 與 `_lens_emit_with_extra`、`_lens_evidence_*`、`_repo_file_lstat_why`、`_read_nofollow_capped`、`_review_reports_segs_ok`、`cmd_evidence_pack` 全家、`_situation_rule_force_exit` 的 `on_force`、`HELP_WHEN`、argparse 與 main 接線
- `scripts/test_lumos.py`:S1 到 S16、S19 與共用讀檔防護等測試
- `skills/lumos-code-loop/SKILL.md`
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`
- `skills/lumos-project-notes/reference.md`
- 編排者附的 `/private/tmp/claude-501/s/101637553636/scratchpad/r2-lens.txt`:這次新增的殘留算不出來,我自己翻 diff 判。patch 不含 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,沒有新增殘留決策或問答重問的跡象。

清理:已照指定的字面指令 `rm -rf /tmp/lumos-seat-work/code-證據包產生與派工注入/資安-sonnet` 刪掉我自己那一層。

最高嚴重度:minor
