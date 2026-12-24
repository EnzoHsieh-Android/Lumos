severity: major

先講結論:這份變更有兩個會做錯事的地方。一是有一支既有測試沒跟著改,本機實跑已經翻紅;二是派工單上的材料檔讀不到時,記帳照樣被擋,還叫人改填不可靠的數字。

## F1 — 型錄提醒那行拿掉字尾,既有測試 `t_kotlin_rulepack_check_unchanged_by_alert_pack` 沒跟著改,會翻紅

severity: major
blocking: 是
引句:「print(f"還沒逐列查證 {len(ids)} 列" + (f":{'、'.join(ids[:_UNVERIFIED_SHOW])}{more}" if ids else ""))」
依據: repro: `python3.14 -B scripts/test_lumos.py -k t_kotlin_rulepack_check_unchanged_by_alert_pack`(在被審工作樹跑,本機有 ast-grep)

```
✗ S21 Kotlin 整套通過時的輸出形狀:stdout 恰好兩行(…) '規則 227 條,問題 0 個\n還沒逐列查證 0 列\n'''
✗ ★對照★ 問題數等於上面列出的問題行數(…) '…規則 228 條,問題 7 個\n還沒逐列查證 0 列\n'
✗ TIMEOUT t_kotlin_rulepack_check_unchanged_by_alert_pack: 超過 180s 未結束
21 passed, 3 failed
```

file: `scripts/test_lumos.py:160093`

- 那支測試的 `shape[1]` 仍要求每行以 `\(只提醒,不影響退出碼\)` 結尾,第 160139 行也用同一個樣式。
- 本次把這個字尾拿掉了,所以兩條斷言都紅。
- 沒裝 ast-grep 的機器會提早返回,看不到紅;有裝的機器(測試註解說 CI 裝了 0.51.1)會紅。
- 第三個 ✗ 是單支 180 秒逾時,我沒有判定它跟這次改動有關。

## F2 — 材料檔讀不到時照樣擋下,違反「分不出來一律放行」,並叫人改填不完整的數字

severity: major
blocking: 是
引句:「if n in counts.values() or n == sum(known):   # 加起來剛好是整份:拆成幾包、全部都給了這一席」
依據: repro: 直接呼叫 `_scope_lines_dispatch_block(R,"code-x","r1","a",2000)`。整份快照 2000 行,派工單只有一席;腳本放在我的臨時目錄,已清掉。

```
== A repo 根 -> 放行        (那一包就是 2000 行,材料寫 repo 相對路徑)
== A 子目錄 -> 擋下         (同一份資料,只換目前目錄)
    governance/review-reports/code-x/r1-pkg-code.patch:讀不到
== B 材料已清掉 -> 擋下
== D 部分讀不到 -> 擋下
    governance/review-reports/code-x/r1-pkg-a.patch:300 行
    governance/review-reports/code-x/r1-pkg-gone.patch:讀不到
  這一席只看了這幾份 → --scope-lines 改填 300
```

file: `scripts/lumos:28836`

- `counts[mp]` 是 None 時,程式既無法判「等於其中一份」,也無法判「加起來等於整份」,卻直接走到擋下。
- **情境 A**:相對路徑只試目前目錄與派工單目錄,不試手上已有的 `repo_root`。從子目錄、或用 `--vault` 從別處記帳,repo 相對路徑的材料全部讀不到。填對的 2000 行因此被擋。
- **情境 D**:兩包裡有一包讀不到,訊息叫人改填 300,只算了讀得到的那包。照做就把假數字寫進改不掉的帳,正是計劃說的「猜了就是假帳」。
- **跟條款不合**:S2 列的放行情形裡有「讀不到」。
- **測試抓不到**:唯一放「讀不到的材料」的案例(管線那例),另一份材料剛好 2000 行,本來就會放行。把「有任何一份讀不到就放行」加上去或拿掉,測試都分不出來。
- **歷史抽樣要照實看**:2026-10-15 之後的 552 筆超上限帳列,今天回算擋 62 筆,沒有一筆是因為讀不到。更早的帳列大量寫 `/tmp/...patch`,現在檔案已清掉,回算會擋;當時記帳時檔案多半還在,所以這不算當時誤擋的證據。它說明的是:材料寫在暫存目錄、記帳前先清掉,就會踩到。
- **建議修法**:任何一份補丁或筆記材料行數是 None 就放行;路徑另外照 `repo_root` 找一次。

## F3 — 風險高的 [keeps] 檢查只在本 repo 的提交樹裡找,測試在別的 repo 時一律被擋

severity: minor
blocking: 否
引句:「bad = _keeps_missing(clauses, ids, names, (lambda nm: _test_name_in_rev(rr, "HEAD", nm)) if first is None else (lambda nm: _test_exists_before(rr, first, nm)))」
依據: repro: 直接呼叫 `_spec_gate_high_keeps`。`t_old` 早就提交在隔壁另一個 git repo,計劃在本 repo。

```
(['[spec-gate] 既有行為: ✗ — 這幾條標了 [keeps] 但測試在計劃建立前的提交樹裡不存在:S1 t_old。…把 [keeps] 拿掉、在預期值表補一列…'], True)
```

file: `scripts/lumos:7565`(`load_platforms` 的平台 `root` 可以指到 repo 外;`_platform_test_index` 的說明寫「haystack 也跨 repo」)

- 跨 repo 或 submodule 的多平台專案,條款綁定那一關找得到測試,這一關的 `git grep` 找不到。
- 風險高的計劃以前不驗這條,現在會被硬擋,訊息還叫人拿掉一個正確的標記。
- 風險低本來就有同樣限制,這次是把它擴到風險高。
- 我只在函式層重現,沒有用 `config.json` 走完整指令,所以降為 minor。

## F4 — 淺複製時,只靠人驗的 [keeps] 條款在風險低那條路新被擋

severity: minor
blocking: 否
引句:「if first is not None and _plan_head(rr)[2]:」
依據: file: `scripts/lumos:16880`

- 輸入:風險低計劃,有一條 `[manual:…] [keeps]`(沒綁任何測試)加一條新行為條款,計劃已提交,在淺複製裡跑。
- 改動前:`bad` 是空清單,放行。
- 改動後:只要 `keeps - ruled` 非空就擋,講「早就有的測試也會看起來像新的」,但根本沒有測試可驗。
- 風險高那條路會先看 `names`,沒有測試就直接回不擋,兩條路不一致。
- 這條是讀程式判的,沒有實跑。

## F5 — 參考用的 .md 被算進「各份加起來」,拆包全給一席時又會誤擋

severity: minor
blocking: 否
引句:「pack = {mp: c for mp, c in counts.items() if Path(mp).suffix in (".patch", ".md")}」
依據: repro: 同 F2 的腳本,案例 C(整份 2000 行,兩包 300 與 1700 全給這一席,另附 18 行的參考筆記)

```
== C 全部兩包+參考 md -> 擋下
  這一席只看了這幾份 → --scope-lines 改填 2018
```

file: `scripts/lumos:28840`

- 歷史派工單常附 `r2-behavior-cases.md`、intake、計劃筆記這類參考檔。
- 一附上,「加起來等於整份」就永遠對不上。
- 計劃寫的是「補丁或筆記材料」,所以字面上照規格;有「補整份進派工單」這條出路,因此只列 minor。

## 本案特定鏡頭

- **風險低計劃的判定是否逐項相同**:不完全相同,差三處。
  - 人裁寫回又標 [keeps] 的條款現在排除,這是計劃要的。
  - 淺複製現在擋,這也是計劃要的。
  - 淺複製加只靠人驗的 [keeps] 是多擋的,見 F4。
- **`_spec_gate_ruled_ids` 在風險高那條路**:語意跟風險低一致,都是「不要求早就存在」。它只差在不併回 `keeps` 集合,而風險高之後本來就不用那個集合。
- **新舊互讀**:治理統計多出的一格只讀 `note` 字串,舊帳讀起來是 0。

## 證據包

誤報: Eb3dd44e0245c 理由:那一處的資源是 `_newline_count` 用 `with open` 開檔,錯誤路徑也會關。

## 固定席筆記(分組答)

- **kotlin規則包**:受影響。型錄自檢的離開碼改成會擋,跟計劃一致;但既有的輸出形狀測試沒跟上,見 F1。
- **design-loop(處置閘第五步)**:不影響。改動只在記帳寫入前多一道擋,沒動 `loop status --disposal`。
- **loop-convergence-recording**:記帳多一條 rc2 路徑,不改收斂判定;誤擋見 F2、F5。
- **lumos-cli-read(search 預設排除)**:不影響,沒動搜尋。
- **guard-kill(rc 優先序、--json 純淨)**:不影響,沒動 guard kill。
- **bound-tests-gate**:不影響,沒動 `code-loop check`。
- **lumos-cli-lifecycle(re-inject 保留區外內容)**:不影響,沒動注入。
- **pitfalls-code-loop**:不影響,沒動分級。
- **只列名的節點**:我沒有逐篇打開,只依改動範圍判斷沒有看到牴觸。

## 這次新增的殘留

自己查了改動範圍:`governance/residual-index.json` 沒有變更;`docs/.governance-log.jsonl` 新增的列只有 design-loop、drift-check、nodehome-check、note-reread 四種,沒有 residual-ask 列。所以沒有換編號或改字重問可查,也沒有第二代理可比。

## 收尾狀態

- 我的臨時目錄已清掉。
- 那次測試有紅,執行器保留了現場 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-d5634bhc`。它不在我被准許刪的那一層,請編排者處理。
- 被審工作樹沒有改動;`git status` 只有原本就未追蹤的卷證資料夾。

最高等級:major(F1、F2)。
