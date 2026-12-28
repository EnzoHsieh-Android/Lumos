severity: major

## F1 新測試自己用一支正則判圍欄與註解,沒用專案既有的實作
severity: major
blocking: yes
依據: file: `scripts/lumos_tests/test_guiding_principle.py:23`
引句:「拿掉 HTML 註解與程式碼圍欄:包在裡面的規則、表格、連結,讀的人看不到,不算有寫。」
`scripts/lumos:7087` 的 `_visible_lines` 明寫是「全檔唯一的 fenced-code 判定實作」,HTML 註解另有 `scripts/lumos:17568` 的 `_plan_sources_uncomment`。其他測試是直接沿用(`test_008_skill_health.py:1046`、`test_012_risk_paths.py:1587`);唯一另寫的一份是因為不能 import,而且配了一致性測試(`test_086_kotlin_rulepack.py:1036`),本檔同檔就在用 `_load_lumos()`,沒有那個理由。

註:`_plan_sources_uncomment` 的說明寫它只給兩個使用者,所以要沿用註解那一半,得先放寬那句。圍欄那一半可以直接換成 `_visible_lines`。我沒跑測試,沒有驗證換過去後現有案例是否全綠。

## F2 對照表的找節與切節是手寫 split,沒用 `_h2_section_lines`
severity: minor
⚠
blocking: no
依據: file: `scripts/lumos:16607`
引句:「body = re.split(r"(?m)^## ", text.split(f"\n## {_GP_TABLE}", 1)[1])[0]」
既有函式負責「取某個二級節的可見行」,註解寫明找節邏輯不准長出第三套。標 ⚠ 是因為測試裡手切節區已有先例(`test_140_finding_rules.py` 的 `t_finding_rules_note_docs` 內 `section()`、`test_023_extract_span.py:882`),那句禁令是否管到測試檔判不準。

## 三問

**1. 分層與依賴方向:對齊。**
- 測試放在 `scripts/lumos_tests/test_<主題>.py`,不帶編號;檔頭四行註解跟 `test_handed_to_ai.py` 同形。
- 讀 lumos 內部常數走 `_load_lumos()`,跟 `test_new_project.py:136` 一樣。
- 用 `_need_src` 守門,跟 `test_140_finding_rules.py` 的 `t_finding_rules_note_docs` 一樣。
- S3 用 `read_text` 讀 `intake.md`。它不是拆過檔的入口頁(`test_lumos.py:253` 的 `_skill_doc_text` 名單),直接讀沒問題。
- 原則放 `Systems/` 可以,`Systems/診斷迴圈先行.md` 這類流程性筆記也放在那裡。
- `about_code` 只列一支測試檔不算不一致:`Systems/測試執行器.md` 與 `Systems/測試假綠形態.md` 也只列測試側的一支檔(`scripts/test_lumos.py`)。`lumos_tests/` 分檔被單獨列為家的情形很少,我只看到這一篇,另有一篇是跟別的檔混列。
- 筆記的 `responsibility`、摘要前綴與 RULE 欄位寫法,跟 `Systems/審查發現收成規則.md` 同形。

**2. 命名與錯誤處理:對齊。**
- `t_guiding_principle_*`、`_gp_*`、`_GP_*` 跟鄰居的 `_hd_*`、`_fr_*` 同一套。
- 斷言用 `check()`,前置用「★前置★」,docstring 帶條款編號。
- `subprocess.run` 帶 `check=True` 與 `timeout`,暫存目錄用 `TemporaryDirectory` 收掉。
- `scripts/lumos` 那一處只改註解,指向計劃的決策。

**3. 第二種做法:不對齊兩條(F1、F2)。**
- `_gp_flat`:我搜過 `scripts/lumos` 與測試分檔,沒看到同功能的正規化函式。
- `_gp_files`:`scripts/lumos:54485` 一帶用同一組 `git ls-files` 旗標,但寫在函式裡面,沒有可直接呼叫的通用掃檔函式,不列。
- 單一來源守衛:沒看到能套用在「原話只有一份」上的既有通用守衛。
- 圖譜健檢 D 段(`scripts/lumos:5146`):它比的是入口檔區塊跟範本是否一致。新測試另外查這一段排在最前面、且整段恰好一份,docstring 也寫明了分工,不算重複。

不對齊共 2 條,其中 major 1 條。

(沒有建臨時目錄、沒有改任何檔、沒有跑測試。)
