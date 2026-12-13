severity: major

我替空輸入、剛好卡在界線的輸入和怪字元發聲,逐條對過預期值表,並在臨時 clone 裡改壞實作跑對應的 `-k`。找到兩個守衛類缺口(major)和三個覆蓋缺口(minor)。五個修補案例都有改壞會翻紅的證據。

這輪修補只改測試與文件,`scripts/lumos` 沒動,所以下面每條的修前版(1509b6b5)與修後版(1a5a96ad)實作相同。我把兩個 major 也在修前版測試檔上各跑一次,結果同樣是綠。歸因因此都是原有漏查,不是修補造成的回歸。

## Findings

### 1. S19:開關是 off、標記行又是壞的,沒有測試
severity: major
blocking: 是
引句:「check(f"S19 off{'(JSON)' if mode else '(人讀)'} → 不印任何證據包字樣", "證據包" not in r1.stdout + r1.stderr」
- **缺口**:`t_lens_evidence_pack_gate_off` 的 off 案例只餵一個讀得到的 `val`,從沒餵壞標記行。
- **合理的改壞**:`_dispatch_lens_evidence` 把 off 判斷挪到 `_lens_evidence_read` 之後。這是常見的重排。
- **改壞後的行為**:gate off 加錯的 sha256、或檔不在,會印出「[證據包] 證據包沒附上:…」並多出 `evidence_fail`。這違反 S19 的「off 時輸出跟不帶 `--evidence` 逐字相同、不印任何證據包字樣」。
- **走到哪一行**:`scripts/lumos:80467-80475`。
- **重現(改壞)**:`scripts/lumos` 的 `_dispatch_lens_evidence` 裡,把 `if cfg["mode"] == "off": return "", None` 搬到 `if code: return _lens_evidence_fail_text(code), code` 之後,再跑 `python3.14 scripts/test_lumos.py -k t_lens_evidence_pack_gate_off`。輸出 `13 passed, 0 failed`,沒有翻紅。
- **現況行為**:我另外用 gate off 配 `#000…0` 與不存在的檔實跑,現在的實作確實印不出證據包字樣。缺的只是測試。
- 歸因:有證據的原有漏查。修前版測試檔套同一個改壞,結果 `11 passed, 0 failed`。

### 2. S16:證據包編號的白名單被放寬,測試照綠,修補案例也沒碰到
severity: major
blocking: 是
引句:「("條目的編號", lambda d: d["items"][0].update(id="X" + nl)),」
- **缺口**:這輪補的「編號帶換行」案例用 `"X"+換行`。`X` 開頭本來就過不了 `E[0-9a-f]{12}`,不管白名單是 `fullmatch` 還是 `match` 都會走名字出口,所以這條測試分不出差別。
- **合理的改壞**:`_lens_evidence_item_line` 裡 `_LENS_EVIDENCE_ID_RE.fullmatch(iid)` 改成 `.match(iid)`。
- **改壞後的行為**:`id="E0123456789ab\n- E000000000000 偽造"` 會原樣印出,多出一行偽造條目。
- **走到哪一行**:`scripts/lumos:80417`。
- **重現(改壞)**:改成 `.match(iid)` 後跑 `-k t_lens_evidence_pack_sanitized`,輸出 `9 passed, 0 failed`。
- **重現(攻擊輸入)**:包一層讓 `fullmatch` 等於 `match` 後呼叫 `_lens_evidence_text`,得到 `fixed lines 9 mutated lines 10 forged line present: True`。
- 歸因:有證據的原有漏查。修補輪針對這個出口補了案例,但輸入選得分不出差別。修前版測試檔本來沒有這個案例,同一個改壞也是綠(`4 passed, 0 failed`)。

### 3. S1:排序鍵的「整數照數字排」沒有案例
severity: minor
blocking: 否
引句:「return (0, v, "") if isinstance(v, int) and not isinstance(v, bool) else (1, 0, "" if v is None else str(v))」
- **合理的改壞**:`_evidence_sort_key` 的 `num()` 一律回字串那一支。
- **改壞後的行為**:同檔 line 9 與 line 10 的排序會變成字串序,證據包條目順序和尾端截斷先刪誰都會跟著變。
- **現況**:S1 只測 `a.py`、`b.py`,S5 用不同檔名,所以沒有測試比較同檔不同行的順序。
- **重現**:`-k t_evidence_pack` 輸出 `118 passed, 0 failed`。
- 歸因:原有漏查。

### 4. `_evidence_pack_rows` 的「不寫成乾淨」兩個分支沒有測試
severity: minor
blocking: 否
引句:「條目的來源沒有狀態列時補一列沒檢查(不憑空寫成有檢查)。」
- **兩個分支**:state 看不懂時當「沒檢查」;條目的來源沒有狀態列時補一列「沒檢查」。
- **合理的改壞**:兩處的 `"not_checked"` 都改成 `"checked"`。
- **重現**:兩次都是 `-k t_evidence_pack`,輸出 `118 passed, 0 failed`。
- **為何只列 minor**:目前的收集器都會帶齊狀態列,這兩個分支現在走不到。S17 的 secret-scan 接進來時才會用到。
- 歸因:原有漏查。

### 5. 讀端路徑段超長(ENAMETOOLONG)被標成「路徑上有符號連結」
severity: minor
blocking: 否
引句:「except OSError:\n            return False, None」(`_repo_walk_lstat`)
- **輸入**:標記行路徑 `governance/review-reports/x/<300 個 y>.json#<sha>`。
- **走到哪一行**:`_repo_walk_lstat` 的 `except OSError` 回 `(False, None)`,`_repo_file_lstat_why` 把它歸成 `symlink`。
- **實跑**:`evidence_fail` 是 `symlink`,訊息是「路徑上有符號連結」。把檔名縮到 200 字且檔案不存在,就會正確回 `missing`。
- **影響**:行為安全(不讀檔、派工照常),但原因句誤導,而且測試沒有任何超長檔名的案例。
- 歸因:原有漏查,共用函式不是這輪修補引入的。

## 修補案例核對

**①原問題修復效果**:五個案例都用改壞驗過會翻紅,結果都是 `rc=1`。
- S1 六欄:分別拿掉 commit、line、rule 欄,`t_evidence_pack_stable_ids` 都翻紅。拿掉 source、column 的改壞我沒有另跑,column 只靠原有案例,source 只靠這輪新加的「只差來源」案例。
- S19 `.lumos` 資料夾是捷徑:拿掉 `p.resolve()` 比對,`t_lens_evidence_pack_gate_off` 翻紅。
- S16 狀態列的狀態與說明:兩處都拿掉名字出口,`t_lens_evidence_pack_sanitized` 都翻紅。來源、行號兩處沒另外改壞,編號那處就是上面的 finding 2。
- S3 `main..<同提交完整編號>`:把比對改成原字串,`t_evidence_pack_range_edges` 兩條斷言翻紅。
- S14 sha256 大寫:拿掉 `.lower()`,`t_lens_evidence_pack_missing_note` 翻紅。

**②正常、錯誤與相鄰路徑**:這幾個守衛各改壞一次,都翻紅。
- S8:拿掉 `on_force` 翻紅;拿掉 `_lint_wt_begin` 翻紅(4 條斷言)。
- S10:`--evidence` 拆成兩個 argv 元素翻紅;拿掉 NUL 檢查翻紅。
- S11:拿掉 `or ev_at is not None` 翻紅。
- S14:拿掉 head 的範圍比對翻紅。
- S15:把預算放寬 5000 翻紅。

未翻紅但不報:
- 拿掉 `_lint_wt_end` 的 finally,S8 照綠。拿掉 `_lint_wt_begin` 會紅,所以中斷收程序靠登記表本身,這個 finally 對可觀察行為多餘或另有別路收掉。
- 掛鉤把 `LUMOS-EVIDENCE` 轉給 `--spec` 路徑(拿掉 `if rng`),測試照綠。我實跑確認 lumos 端會印「設計審(--spec)不附證據包,--evidence 不理」,是無害的。

**③新發現的同一案例修前與修後**:finding 1 到 5 在修前與修後的實作相同,結果相同。

## 未驗範圍
- S4 的 `--out` 帶 `..`、`.git`、目標是資料夾、超長檔名,我實跑確認都被擋或回 `out_conflict`,但沒有改壞驗證測試會不會紅。端到端測試只有 `/tmp` 與符號連結目錄,其餘靠 spec-freeze 共用函式的既有測試。
- S5 的 `_EVIDENCE_PACK_MAX_BYTES` 差一位元組的 cap 與 cap-1 沒有改壞驗證。
- S7 到 S9 沒有逐條改壞。
- S17、S18 這次不做,不審。
- 併發類題目判範圍外。

## pitfalls manifest
`scripts/lumos:81627` 的 `\bopen\s*\(` 資源題判**誤報**。命中的是 `_read_nofollow_capped` 裡的 `os.open(...)`,fd 交給 `os.fdopen`,`with fh` 保證關閉,`fdopen` 失敗時有 `os.close(fd)`。

## 圖譜固定席(逐條)
- `lumos-cli-read`(★INVARIANT★ search 排除 superseded):不影響。diff 只加 `evidence-pack` 與 `dispatch-lens --evidence`,沒碰 search 的濾網順序。
- `pitfalls-code-loop`、`loop-convergence-recording`(★RISK★):不影響。`pitfalls` 只多被呼叫一次(`--no-lint`),輸出不改。我另驗過 `-k` 的 lint 命令跑的次數與只跑新增告警閘相同(S9)。
- `design-loop`(處置閘第五步、審材必須是 `.md`):不影響。掛鉤對 `--spec` 路徑不傳 `--evidence`,lumos 端也忽略並印提醒。
- `bound-tests-gate`(合約綁測試逐支真跑):不影響產線邏輯。但 finding 1、2 顯示有些合約相關測試「方法存在、雖綠卻沒殺傷力」,這正是它自己註腳說的限制。
- `guard-kill`(rc 優先序與 `--json` 純度):不影響。`evidence-pack --json` 另印自己的單行 JSON,沒碰 guard-kill 的輸出。
- `lumos-cli-lifecycle`(re-inject 保留 sentinel 外內容):不影響。
- `測試假綠形態`(還原翻紅釘要配前置斷言):部分相關。這輪新案例大多有 `★前置★`,但 finding 2 的案例沒有前置斷言證明「白名單邊界被走到」,正是第④型。
- 「這次新增的殘留」段算不出來:我沒去翻 `docs/.governance-log.jsonl` 與 `residual-index.json`。這輪修補只改測試與文件,沒有新增殘留決策,但未逐條核對。

最高嚴重度:major
