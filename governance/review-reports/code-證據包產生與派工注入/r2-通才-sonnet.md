severity: minor

(我只讀了 `r2-pkg-src.patch`、`r2-lens.txt`、`r2-manifest.json`、`r2-repair-binding.json`、`r2-behavior-cases.json`。r1-* 沒讀。實驗都在我的臨時 clone,最後已刪。有一個程序在刪除當下還握著我的目錄,刪完後確認目錄已不存在,但 `ps` 仍數到 1 個含該路徑字樣的程序,可能是我自己的 grep。)

## Finding

### F1 密鑰命中只差 fingerprint 時被併成一筆,「逐條必答」少一條
severity: minor
blocking: 否
引句:「for k in ("column", "commit", "fingerprint"):」
- 位置:`_evidence_pack_items` 與 `_EVIDENCE_ID_FIELDS`,在 `scripts/lumos` 的證據包段。
- 去重與編號只看六欄 `source、file、line、rule、column、commit`。`fingerprint` 只是事後附帶的欄位,不參與去重。
- 失敗場景:兩筆 `secret-scan` 命中,`file`、`line`、`rule` 相同(同一行有兩把同規則的密鑰),只有 `fingerprint` 不同(AAA、BBB)。
- 我對 `_evidence_pack_build` 餵這兩筆,輸出的 items 只剩 1 筆,且狀態列 `omitted` 是 0,也就是靜默少了一條。派工段「下面每一筆密鑰命中都要逐條回答」因此少問一題。
- 目前走不到:`_evidence_pack_collect` 只收 lint 與 pitfalls,還沒接 secret-scan。程式碼與注解卻已把 `fingerprint` 當密鑰條目的必備欄位。等 secret-scan 接進來才會變成真缺口。
- 歸因:有證據的原有漏查。修前 51f9d242 與修後同一輸入都是 1 筆。
- 重現(臨時 clone,已刪):
  - `m._evidence_pack_build("a"*40,"b"*40,[{"source":"secret-scan","state":"checked","detail":"s"}],[{"source":"secret-scan","rule":"k","file":"a.txt","line":3,"fingerprint":"AAA"},{"source":"secret-scan","rule":"k","file":"a.txt","line":3,"fingerprint":"BBB"}])`

### F2 設定讀取器是第三份逐字複本
severity: minor
blocking: 否
引句:「cfg["warnings"].append(".lumos/config.json(或 .lumos 資料夾)是捷徑檔,不跟過去讀,證據包開關用預設 on")」
- `_evidence_pack_config` 的「捷徑檔、讀不了、整份不是物件、子物件不是物件」四段,跟 `scripts/lumos:13588` 的 `_note_lint_config`、`scripts/lumos:54750` 的 `_nodehome_config` 同一形狀。
- 代價是下次有人改「捷徑檔不跟」的規則,要改三處。
- 計劃明寫「形狀照抄」,所以我只列為維護風險,不是行為錯。

## manifest(1 條)
- `scripts/lumos:81627` 的 `\bopen\s*\(`:誤報。
- 命中的是 `_read_nofollow_capped` 裡的 `os.open(...)`。`fdopen` 失敗時有 `os.close(fd)`,成功時由 `with fh:` 關閉。讀檔出錯走 `except OSError`,fd 已在 `with` 內釋放。
- 開檔前已經先 lstat 篩掉非一般檔,所以 FIFO 卡住的情形走不到。

## 圖譜固定席(8 篇,逐條答)
- `pitfalls-code-loop`(RISK)、`loop-convergence-recording`(RISK)、`reversibility-governance-ledger`(RISK):不影響。這份 diff 沒碰風險分級與審查迴圈記帳。`pitfalls` 只被 `evidence-pack` 以 `--no-lint` 在同程序呼叫,不改它的輸出形狀。
- `guard-kill`(rc 優先序、`--json` 純度):不影響。動到的 `_situation_rule_force_exit` 與 `_situation_rule_signals` 只多一個 `getattr(st,"on_force",None)`。guard kill 不設這個回呼,行為相同。
- `lumos-cli-read`(search 排除 superseded):不影響,沒碰 search。
- `bound-tests-gate`:不影響,沒碰 code-loop check 的跑測邏輯。
- `lumos-cli-lifecycle`(re-inject 只覆蓋 sentinel 之間):不影響。掛鉤檔有改,但 re-inject 邏輯沒動。
- `design-loop`(處置閘第五步):不影響。`--spec` 路徑只多一行「不附證據包」提醒。`_lens_emit_with_extra` 的 `prefix=None` 預設與舊呼叫(`_dispatch_lens_spec_with_arch`)相容。
- 殘留段:「這次新增的殘留算不出來」。我只讀了 diff,沒有翻 `residual-index.json` 與 `docs/.governance-log.jsonl`,所以這段合約我不判。
- 補充:`_lint_new_tools` 新增的 `_LINT_WT_REG["work"]` 登記與清除,跟同檔既有的工作樹模式與秘密掃描(`:47536/47573`、`:61162/61177`)寫法相同,沒有互蓋。

## 三問與已驗主張
1. **原問題的修復效果**:
   - G8 截斷(修前 `51f9d242`、修後 `531d1bb`):用 6000 筆中文長檔名 lint 條目加 1500 筆中文長檔名密鑰條目造最壞輸入。
     - 修前:`ValueError 證據包刪完可刪的來源還是超過 1048576 位元組`。
     - 修後:寫出 986245 位元組、1841 筆,lint 狀態列記 `omitted 5659`。
     - 歸因:有證據的修復。
   - G1 讀檔防護:對正常路徑、檔案符號連結、上層目錄符號連結、`..`、結尾 `/`、尾端 `\x00` 六種輸入,修前修後結果相同(`None/symlink/symlink/outside/outside/sha_mismatch`)。
     - 這是「共用化後保留原行為」的證據。
     - 修前本來就擋,所以不是「修好」的證據。
2. **修補處的正常、錯誤與相鄰呼叫路徑**:
   - `_lens_evidence_read` 另外在修後驗過:`/` 開頭、`//`、`./`、目錄、不存在、base 或 head 範圍錯、三點範圍、亂字串範圍,結果都對(`outside/outside/outside/missing/missing/range_mismatch`)。
   - 小寫與大寫的 sha256 都過。
   - `evidence-pack` 在 `38be4609e~2..38be4609e` 與 `~1..` 兩個範圍都成功寫出,0 筆、三列來源狀態都是 checked。
   - 同範圍的 `pitfalls --diff --json --no-lint` 也是 0 筆 claims,兩邊一致。
   - 未驗:`spec-freeze` 的 126 案我沒重跑(行為案例也註明修前原始輸出沒另存)。
3. **整體**:沒有「修補造成回歸」的證據。我不寫整體無回歸保證。

## 未驗範圍
- `dispatch-lens --evidence` 端到端:我跑了一次,但本機圖譜那段太慢,等不到結果(我用 `--deadline` 以外的預設路徑)。所以 `_lens_emit_with_extra` 的 JSON 與人讀輸出只靠讀碼判斷,沒有實跑到最後一行。
- 掛鉤的 `--evidence=` 舊版 lumos 退路只靠讀碼。判斷:argparse 舊版會回 rc2 空輸出,`ev_at` 的索引過濾對。
- 未驗:`_evidence_lint_row` 的 `partial` 與各類沒跑到的字樣,我沒造對應輸入。
- 未驗:SIGTERM 與 Ctrl-C 的收尾路徑。

最高嚴重度:minor
