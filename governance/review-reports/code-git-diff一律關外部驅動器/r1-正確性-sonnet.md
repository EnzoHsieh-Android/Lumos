severity: minor

我已用 python3.14 在臨時目錄實跑 `_content_diff_unguarded`、做變異測試、並用真 git 驗了旗標位置。臨時目錄已刪。

### C1 比較式排除只涵蓋「"diff" 直接是 Compare 的一邊」,`in ("diff","show")` 與 `choices=["diff",…]` 仍被當成 git 呼叫
severity: minor
blocking: 否
判準:不是這份 diff 造成的錯誤行為,是議題要修的原病(靠改鍵名繞)留了一個沒補的縫;目前真代碼無此寫法,所以不擋。
引句:「預設每一處都算(寧可多報),只排除確定不是組指令的位置:字典的鍵、下標、get/pop/setdefault 的第一個參數、比較式的一邊。」
- 走法:`if sub in ("diff","show"): pass`,"diff" 的父節點是 Tuple,不是 Compare。`not_command` 回 False。範圍取成那個 Tuple,裡面沒有旗標,所以回報 `[(1, ...)]`。
- 同樣會誤報的寫法:`p.add_argument("cmd", choices=["diff","show"])`、`sp.add_parser("diff")`、`s.startswith("diff")`、`print("diff")`。我逐一實跑,全部回報。
- 議題筆記把「比較式裡的 diff」列為刻意少抓,但 `x in ("a","diff")` 這個最常見的比較寫法沒有被排除。形狀樣本只測了 `"diff" in opts` 和 `sub == "diff"` 這兩個直接形態。
- 目前 `scripts/lumos` 全文實跑回空,所以現在不會紅。未來有人寫 `in (...)` 或加 `add_parser("diff")` 會再被逼改名,就是第五次。

### C2 旗標順序判斷只看 `"--"`,沒看 `--end-of-options`,而且「依原始碼順序」沒有測試釘住
severity: minor
blocking: 否
判準:都是測試或判法的精度問題,不會讓現有 39 處出錯。
引句:「在第一個 "--" 之前,而且後面沒有 --ext-diff 蓋掉它。」
- `run(["git","diff","--end-of-options","--no-ext-diff"])` 判為有防護。我實測 git 2.39.2:`git diff --end-of-options --no-ext-diff HEAD~1 HEAD` 回 `fatal: option '--no-ext-diff' must come before non-option arguments`。這樣寫其實沒有防護,但判法放行。現有 39 處都把旗標放在 `--end-of-options` 之前,所以不影響現況。
- 變異:把 `sorted(... key=(lineno,col_offset))` 的排序拿掉(`key=lambda c: 0`),形狀樣本、真實程式的三處翻紅案例全綠。我實跑確認兩個差異輸入。
  - `run(["git","diff", g("--"), "--no-ext-diff"])`:原本回報,變異後回空,變成漏報。
  - `run(["git","diff", g("--ext-diff"), "--no-ext-diff"])`:原本放行,變異後回報。
- 原因是 `ast.walk` 是廣度優先,巢狀呼叫裡的常數會排到後面。排序是承重的,但沒有樣本釘它。
引句:「('run(["git", "diff", "--no-ext-diff", "--ext-diff", "-p"])', 1, "後面的 --ext-diff 蓋掉防護"),」

### C3 同一呼叫的位置參數裡有多份指令清單時,一份的旗標會替另一份背書
severity: minor
blocking: 否
判準:寫法牽強,現有程式沒有,不擋。
引句:「範圍:先找包住它的那一次呼叫的位置參數(關鍵字參數的值不算);不在呼叫裡就看它所在的那份清單」
- 走法:`runall(["git","diff","HEAD"], ["git","diff","--no-ext-diff"])`。兩個 "diff" 的最近呼叫都是 `runall`,範圍是兩份清單,旗標只有一份有,判為有防護,回空。
- 「for 標頭兩份清單只有一份帶旗標」的樣本會抓到這種寫法,但同樣兩份清單換成呼叫的位置參數就漏了。
- 同類的寬鬆還有:`run(["git","diff"], "--no-ext-diff")` 這類旗標落在別的位置參數也算過。

### 鏡頭 4:實跑結果
- **真代碼**:對 `30d1d41` 版的 `scripts/lumos`(92240 行)跑 `_content_diff_unguarded`,回空。一次約 7 秒,測試裡呼叫約 4 次,可接受。
- **丟例外的合法 Python**:我試了型別註記、`type X = ...`、t-string、match、decorator、docstring、海象運算子、`**` 字典展開、bytes 含非 UTF-8、lambda、推導式,都沒有丟例外。
- **漏報**(判有防護、實際不安全),都在議題清單內或很牽強:
  - `-G --no-ext-diff`:旗標被當成正規式參數。
  - `run([...,"diff"], "--no-ext-diff")`。
  - `--end-of-options` 之後的旗標(見 C2)。
  - `"--ext"` 這類縮寫蓋掉旗標。
- **誤報**:見 C1。
- **git 實測**:git 2.39.2,`GIT_EXTERNAL_DIFF` 指向會寫標記檔的腳本。
  - 這次補的 9 種形狀都不觸發驅動器,帶旗標與不帶時輸出逐字相同。形狀是 `--name-only -z`、`--name-status -z -M`、`--numstat`、`--cached`、`--end-of-options`、`-G` 與 `--diff-filter`、`--literal-pathspecs` 在 diff 前、`-- pathspec`。
  - 對照組 `diff -p HEAD` 不帶旗標會跑驅動器,帶了不跑。
  - 旗標放在修訂之後也可以。
  - 只有放在 `--end-of-options` 之後才會被 git 拒絕。
  - 結論:補旗標沒有改變任何原有輸出。
- **變異(把判法改壞)**:13 種裡 12 種翻紅,只有「拿掉排序」照綠(見 C2)。這 12 種是:`guarded` 永遠 True、`not_command` 永遠 True、拿掉 `"--"` 檢查、拿掉 `--ext-diff` 檢查、沒旗標也算有防護、範圍改成整個敘述、關鍵字參數值也算、拿掉比較式排除、拿掉 bytes、getter 改成永遠 True、for 標頭改成整句、bytes 不解碼。
- **範圍外佐證**:這支測試只掃 `scripts/lumos`。我沒有去列舉 hooks、其他 `*.py`、`*.sh` 的 git diff 呼叫,diff 也沒宣稱涵蓋它們。

### 圖譜固定席
- `lumos-cli-read` 的 search 排除 superseded 合約、`測試假綠形態` 的「還原翻紅釘要有前置斷言」、`design-loop` 處置閘、`guard-kill` 的 rc 優先序與 json 純度、`lumos-cli-lifecycle` 的 re-inject、`bound-tests-gate`:這份 diff 只在 git 呼叫補參數與改一支掃描測試,不改任何一條合約的行為,判不影響。
- `bound-tests-gate`:它會對綁定測試逐支真跑。被改的 `t_lumos_content_diffs_all_disable_external_drivers` 保留了「前置斷言(≥3 處帶旗標的呼叫)」,符合 `測試假綠形態` 那條合約要求的前置斷言,沒有破壞。
- `pitfalls-code-loop`、`loop-convergence-recording`(RISK 席):diff 沒碰 pitfalls 或 loop 的記帳邏輯,不影響。
- 超過上限只列名的節點:已讀名稱,沒有可對應的行為變更,無 finding。
- 沒有「帶殘留徽章」或「新增殘留」段,不需逐型答。
- 角色卡:未附,略過。

### 已讀無 finding 的部分
- 三篇筆記的更新(議題、`guard-kill`、`棧別提問表態閘`)已讀,沒發現錯誤。議題筆記的「刻意少抓」與「兩邊都抓不到」清單和實跑一致。C1 提到的 `in (...)` 是清單外的缺口。
- `scripts/lumos` 的 39 處補旗標,逐處檢查過位置:都在 `diff` 之後、`--`、`--end-of-options` 與修訂之前。

### 在 repo 跑過的 git 指令
只有 `git -C /Users/enzo/harness/lumos-scan-literal show 30d1d41a6c9f5c360e9025bdd7bc46898ed375ca:scripts/test_lumos.py` 與 `show ...:scripts/lumos`,都是唯讀。其餘 git 實驗都在臨時目錄的 repo 裡用 `git -C` 執行。

最嚴重 severity 是 minor,blocking 共 0 條。
