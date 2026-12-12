severity: minor

本席在臨時 clone 實跑,沒找到會讓行為出錯或毀資料的缺陷,只有一條文件接線的 minor。

實跑範圍是這幾項:
- 在 clone 裡建了本地 `main` 指到 `38be4609e`,再對 `38be4609e..HEAD` 跑 `evidence-pack`。
- 連跑三次,產出的 sha256 都是 `5e67953d…`,逐位元相同。
- 再用 `dispatch-lens --json --no-cache --evidence=…` 讀回。證據包段排在圖譜段前、`evidence_text` 有值、`evidence_fail` 為 None。
- 注入框和來源狀態列的格式都正確。

**沒跑成的部分**:`-k evidence_pack` 與 `-k lens_hook` 測試沒跑成,因為這台機器沒有 `timeout` 指令。所以測試是否通過這一席沒有驗證,以下結論只來自讀碼和上面那次實跑。S17、S18 的測試函式在 `scripts/test_lumos.py` 裡不存在,這是計劃範圍 6 本來就不做,不算缺陷。

## Finding 1:證據包功能沒接進代碼審的操作文件
severity: minor
blocking: 否
引句:「`lumos evidence-pack` 只寫卷證檔,不寫帳;不跑它,其他流程照舊。」

- 代碼審的操作文件完全沒提這個功能:
  - `skills/lumos-code-loop/SKILL.md:65` 和 `reference.md:611` 的圖譜鏡頭段只講 `LUMOS-IMPACT` 與 `LUMOS-ROLE-CARDS`。
  - `skills/lumos-project-notes/commands/06-代碼審與推送.md:48-60` 的速查表也沒有。
  - 全 repo 在 `skills/` 與 `commands/` 底下 grep `evidence-pack`,結果是 0 筆。
- 對照 spec-freeze:它在 `skills/lumos-design-loop/SKILL.md`、`templates.md`、`commands/05` 都有寫。
- 三個月後的接手者照 code-loop skill 派席,不會在凍結材料那步跑 `lumos evidence-pack`,派工詞也不會有 `LUMOS-EVIDENCE:` 行,掛鉤傳不出參數。整個功能靜默用不到,也沒有任何告警。
- 計劃的 `lands_in` 與 diff 都沒列這三處,屬於漏接線。
- 計劃回退節那句「不跑它,其他流程照舊」是合理的降級,但沒有任何文件叫人去跑它。

## manifest 判定

唯一一條 claim 是 `scripts/lumos:78947` 的 `open(` 資源類型樣。它是誤報。
- 證據包段使用的讀檔是 `_lens_evidence_load` 裡的 `os.fdopen(fd,"rb")` 加 `with`,會確定關閉。
- 寫檔走 `_write_bytes_atomic`。
- 我實跑時證據包把這條 claim 收成 `pitfalls/資源`,證實它是既有的正規式命中,不是這次新增的洞。

## 圖譜固定席

hook 這次沒附固定席節點(鏡頭超時),我改看這次實際牽連的三篇 Systems 與計劃,逐條對程式。

- **Systems/證據包**:不影響,內容與實作一致。逐項對過的有:
  - 失敗代碼九個:`_LENS_EVIDENCE_FAIL_CODES` 與 `_LENS_EVIDENCE_FAIL_REASONS` 的鍵集合相同。
  - `evidence_fail` 欄位、`evidence_pack.gate` 開關鍵、`LUMOS-EVIDENCE:` 標記行格式都吻合。
  - 摘要行沒有程式碼推得出的現況描述。
- **Systems/派工鏡頭 證據包段**:不影響。
  - `prefix` 參數:排在最前、rc0 併進 `text`、圖譜段失敗時只放欄位。
  - 其他呼叫端(`_dispatch_lens_spec_with_arch` 在約第 80043 行)沒傳 `prefix`,行為與舊版相同。
  - 沒帶證據且沒有附加段時,輸出仍原樣交回,所以掛鉤靠「rc2 加空輸出」認舊版的合約沒壞。
- **Systems/codex-harness 證據包標記**:不影響。
  - `_extra_text` 順序是證據包、角色、架構,與文字相符。
  - 舊 lumos 回 rc2 空輸出時,`i != ev_at` 只拿掉那一個元素,重叫後圖譜段照附。
  - 新 lumos 配舊掛鉤時,標記行只是派工詞裡的一行字,不傳參數,不出錯。
- **`LENS_FAIL_REASONS` 與 `_LENS_FAIL_CODES` 的鍵集合相等規矩**:不受影響。
  - `_LENS_EVIDENCE_FAIL_CODES` 另立一組、不進 `_LENS_FAIL_CODES`,所以 dispatch-lens 不會因證據包失敗而非零結束。
- **`_lint_new_tools` 新增的 `_LINT_WT_REG["work"]` 兩行**:不影響其他呼叫端。
  - 另外兩個使用登記表的地方(`--worktree` 模式與 choice-kill)不經 `_lint_new_tools`。
  - 它們只在登記表為空時才自己設 `work`,不會互相覆蓋。
- **`_situation_rule_force_exit` 新增 `on_force` 回呼**:不影響。沒設回呼就是空動作,例外也被吞掉,既有呼叫端行為不變。

severity 總結:max severity 為 minor(僅 1 條,文件接線漏掉代碼審操作文件)。臨時目錄已用原指令刪除。
