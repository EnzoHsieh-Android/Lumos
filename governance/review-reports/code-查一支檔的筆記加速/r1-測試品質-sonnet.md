severity: major

新測試的結果不變題站得住,但有四個改壞照綠,量測腳本也有一個看不見「沒查到」的洞。

我在自己的複本(072d95c38)上做了下面的驗證:
- **基準**:`t_impact_files_stdin` 23 過、`t_impact_hook_multi_one_process` 55 過、`t_dispatch_lens_spec_one_process` 7 過。
- **預期值來源**:把 S2 的 7 個查詢和 S4 的全部字面值拿到 `f56fbe08d` 的舊程式上重跑(S2 只跑「只寫檔名也算」的預設值),全部相等。預期值不是照新程式輸出抄的。
- **有抓到的改壞**:`--files-stdin` 丟掉 `incidents_only` 會紅。

### F1 掛鉤一次查多支時拿掉時間上限,測試照綠
severity: major
blocking: 是
引句:「result = subprocess.run(cmd, input=json.dumps({"files": sent}).encode("ascii"), capture_output=True, timeout=timeout)」
file: `scripts/hooks/claude/impact-hook.py:1078`
依據: repro: 在複本把該行的 `timeout=timeout` 改成 `timeout=None`,跑 `python3.14 scripts/test_lumos.py -k <名>`
```
hook_no_timeout2 t_codex_s1 rc 0 ['16 passed, 0 failed, 2 skipped(來源 repo 專用)']
hook_no_timeout2 t_impact_hook rc 0 ['261 passed, 0 failed']
hook_no_timeout2 t_lwt_r1_budget_from_entry rc 0 ['1 passed, 0 failed']
```
- **原因**:`_ib_run_until` 和 `fake()` 都不看傳進來的 `timeout`。既有的「內層逾時 ≤22.5」斷言(`test_037_impact_hook.py`)只走單檔路徑。
- **失敗場景**:沒有內層上限時,外層天花板會先把整支掛鉤砍掉。已算好的筆記推不出來,冷卻標記也撤不掉。這正是 S6 要保的行為,以前單檔路徑就出過同樣的事。
- **建議**:在多檔替身裡記下 `k["timeout"]`,斷言它是正數,而且明顯小於外層天花板。兩個工作區時,第二組的值不得超過剩餘預算。

### F2 設計審附筆記拿掉剩餘預算的時限,測試照綠
severity: major
blocking: 是
引句:「capture_output=True, timeout=max(1.0, deadline - _time.monotonic())).stdout」
file: `scripts/lumos:102708`
依據: repro: 把該處改成 `timeout=None`,跑 `python3.14 scripts/test_lumos.py -k t_dispatch_lens_spec`
```
lens_no_timeout2 t_dispatch_lens_spec rc 0 ['257 passed, 0 failed']
```
- **原因**:卡住那題用的替身以旗標檔判定逾時,既有的 `slow_run` 用 `k.get("timeout") or 2.0` 兜底,所以傳 `None` 也過。
- **失敗場景**:某一支查詢卡住時,派工鏡頭跟著無限卡住,被外層砍掉後一篇筆記都沒附。計劃要求「時間上限是剩下的預算」。
- **建議**:替身斷言 `0 < k["timeout"] <= _LENS_SPEC_BUDGET`。

### F3 掛鉤送給查詢程序的查詢內容整個丟掉,測試照綠
severity: major
blocking: 是
引句:「sent = [{"file": it["file"], "incidents_only": it["in_cooldown"], "payload": it["payload"]} for it in items]」
file: `scripts/hooks/claude/impact-hook.py:1074`
依據: repro: 把 `"payload": it["payload"]` 改成 `"payload": {}`,逐支跑下列四個測試
```
t_impact_hook_multi_one_process rc 0 ['55 passed, 0 failed']
t_impact_hook_old_lumos_fallback rc 0 ['8 passed, 0 failed']
t_codex_s1_impact_apply_patch rc 0 ['9 passed, 0 failed']
t_impact_hook_failure_voice_multifile rc 0 ['4 passed, 0 failed']
```
- **失敗場景**:一次改多支檔時,改動文字沒送到 lumos。排序失去查詢詞,效能檢核題和 Kotlin 決策列都不再出現,而且沒有任何失敗說明。
- **建議**:在多檔題裡抓 `input`,斷言每項的 `payload` 含 `query` 與 `delta_text`,值來自手寫的補丁。`.kt` 檔另斷言 `delta_new`。

### F4 `--diff` 安靜少一支檔的改壞,測試照綠
severity: major
blocking: 是
引句:「except Exception as e:      # 一項壞掉不可以讓其他項跟著沒有;--diff 不接,照舊整個失敗」
file: `scripts/lumos:98541`
依據: repro: 把同樣的 `try/except`(含同一句 stderr 訊息,回 `1, None`)移進 `_impact_one`,跑下列三個測試
```
diff_swallow2 t_impact_files_stdin rc 0 ['23 passed, 0 failed']
diff_swallow2 t_impact_diff rc 0 ['82 passed, 0 failed']
diff_swallow2 t_impact_diff_keeps_homes rc 0 ['5 passed, 0 failed']
```
- **背景**:這是設計審後才加的要求(「`--diff` 遇到例外照舊整個失敗,不可變成安靜少一支」),沒有任何測試考它。如果改壞時不印 stderr 訊息,S5 的題目會紅,但紅的原因是訊息不見,跟 `--diff` 無關。
- **失敗場景**:日後有人把接例外搬進共用函式,代碼審的固定席就會缺一支檔的合約,而離開碼仍是 0。
- **建議**:加一題,讓 `_match_incident_triggers` 對某支檔丟例外,跑 `cmd_impact_diff`,斷言例外傳出來。

### F5 量測腳本看不到沒查成,壞掉的新版會量成變快
severity: major
blocking: 是
引句:「設計審的派工附筆記走另一條路,另外拿最近 10 份計劃各量一次」
file: `governance/review-reports/查一支檔的筆記加速/measure-time.py.txt:21`
依據: repro: 讓複本的 `cmd_impact_files` 一進去就 `return 2`,對本案計劃跑 `dispatch-lens --spec … --json`,再還原跑一次
```
壞版:rc 0 secs 3.4 code 1 skipped 1
好版:rc 0 secs 4.8 code 1 skipped 0
```
- **原因**:`go()` 只記時間、逾時與離開碼,不看輸出。`--spec` 的內部預算是 30 秒(`_LENS_SPEC_BUDGET`),小於腳本的 42 秒上限,超預算時照樣離開碼 0、把檔列進 `skipped_files`。
- **失敗場景**:設計審這條路的「逾時次數」在正常情況下恆為 0。新版整批略過時,S8 看起來是大幅改善。
- **建議**:`--spec` 模式解析 JSON,逐筆列 `code_files`、`skipped_files` 與附上的節點數。有略過就計成逾時,新版附的節點少於舊版就判這次量測無效。合併範圍那條路也至少要比兩邊輸出有沒有附到筆記。

### F6 一次查多支的 `--top`、`--min-score`、`--depth` 沒有題目
severity: minor
blocking: 否
引句:「rc, data = _impact_one(it["file"], repo, preloaded, ranked=ranked, depth=depth, top=top, min_score=min_score,」
file: `scripts/lumos:98598`
依據: repro: 拿掉 `depth=depth, top=top, min_score=min_score`,跑 `-k t_impact_files_stdin`
```
files_drop_flags t_impact_files_stdin rc 0 ['23 passed, 0 failed']
```
- **失敗場景**:計劃末輪寫「`--top`、`--min-score`、`--depth` 也跟單支查詢同義、同預設」。目前掛鉤和派工都不帶這三個旗標,只有手動呼叫會拿到被忽略的結果。
- **建議**:從命令列帶 `--top 1 --depth 1` 走一次,跟 `--file` 同旗標的輸出比。

### F7 比對腳本在兩邊都失敗時會報 0 筆不同
severity: minor
blocking: 否
引句:「另抽 200 支檔帶查詢詞、5 個範圍用 `--diff`,完整輸出應逐字相同」
file: `governance/review-reports/查一支檔的筆記加速/compare-old-new.py.txt:58`
依據: file: `governance/review-reports/查一支檔的筆記加速/compare-old-new.py.txt:87`
- **現況**:只有 B 段的排序版有防空判斷(文字分數大於 0)。
  - C、D 單支、E 段只比 `[rc, stdout]` 相不相等,不要求 rc 為 0 或輸出非空。
  - A 段查得到筆記的支數為 0 也不判無效。
  - `report()` 比 0 筆也照過。
- **失敗場景**:合併範圍取不到、或兩邊都因同一個環境問題回空,卷證仍寫「不同 0 筆」。讀原始輸出時看得到「比 0 筆」「共 0 字」,但離開碼是 0。
- **建議**:各段加下限(筆數大於 0、rc 為 0、輸出字數大於 0),不達就計入 `bad_total`。

### 條款逐條對照
| 條款 | 對照結果 |
|---|---|
| S1 | 只靠比對腳本。末輪要求的查詢詞、有分數筆數、5 個 `--diff` 範圍、一邊一個程序都有寫進去,缺口見 F7。我沒有跑這支腳本。 |
| S2 | 表列寫法與三種輸入變形都有斷言,預期值已在舊版核實。 |
| S3 | 抽取次數、兩個核對函式 0 次、兩種查詢順序都考到。 |
| S4 | 斷詞次數、等於單獨查、字面分數與命中詞都考到,字面值已在舊版核實。 |
| S5 | 三項、例外、兩種格式、擋下案例(多於表列的八次)都考到。旗標同義沒考(F6),`--diff` 不接例外沒考(F4)。 |
| S6 | 程序數、部分推送、標記、半個中文字、各失敗原因都考到。時限與查詢內容沒考(F1、F3)。 |
| S7 | 七種引用加順序與統計都有字面值。 |
| S8 | 只靠量測腳本。`--first-parent`、去重、取滿 20、逾時算 42 秒、另量 10 份計劃都有實作,缺口見 F5。 |
| S9 | 新旗標只試一次、冷卻中只查事故、沒輪到的列名與撤標記都考到。 |
| S10 | 考本 repo 全部筆記(目錄在才跑)加 S2 語料。 |
| S11 | 一個程序、卡住、回 `null` 三題都考到。時限沒考(F2)。 |

### 被改的既有測試
- **test_019**:次數由 3 改 2 符合新行為,還多了「再問一輪不重掃」,沒有變弱。
- **test_037**:兩處替身改成一次查多支的形狀,原本守的推播、失敗說明、事件帳都還在。
- **test_039**:逾時改成「那一行讀不懂」,哨兵輸出點仍走得到;真逾時由新題的卡住案例考。
- **test_046 與 test_099**:只跟著函式改名或拆段,守的事沒少。

固定席筆記和證據包都沒附上,圖譜鏡頭沒有逐條可判的內容。沒有跑全套,沒有改 repo 任何檔;我的臨時目錄已刪掉。
