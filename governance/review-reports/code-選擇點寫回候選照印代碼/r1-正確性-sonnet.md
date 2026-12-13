severity: clean

我讀完整份 diff,也對照了 `scripts/lumos` 的實際程式。我沒有找到會出錯的行為,所以沒有 finding。

**正確性(逐 hunk)**
- **`scripts/lumos` 的 `show()` 改成 `_clause_body_of(line, keep_code=True)`:** 這個參數是既有的,`keep_code=True` 的呼叫端本來就有。我用幾個具體輸入實際執行過:
  - 代碼裡夾 ESC 控制字元時,`_scope_show` 內的 `_kill_esc(hidden=True, wide=True)` 會印成 `\u001b`,跳脫沒有退步。
  - 未閉合的反引號會原樣保留,不崩。
  - 截斷是在跳脫之前先切 60 字,所以很長的代碼不會撐爆畫面。
  - 只有 `show()` 受影響。`_clause_body_of` 的預設行為不變,指紋與其他呼叫端沒有被牽動。
- **`keep_code=True` 不剝其他行內標記:** `[[連結]]` 與 `**粗**` 這類標記現在會原樣印出。這只影響顯示、不碰資料,我給不出會讓人誤判的具體場景,所以不報。
- **新測試的案例:**
  - 候選清單案例要的是 `S1(範圍第 1 項)當使用者開啟頁面,系統 應 回 \`EMPTY_PAGE\` ...`,舊版會印成「回  並」,所以修前會紅。
  - 確認畫面案例用 `--parent S1` 走旗標路徑。
  - 兩個案例對的都是輸出文字,不是結構檢查,獨立判準足夠。
  - 我跑了 `python3.14 scripts/test_lumos.py -k t_situation_rule_point_parent_csharp`,結果 13 passed, 0 failed。
  - 候選清單、單一候選自動帶、旗標三條路徑共用同一個 `show`,Kotlin 路徑不另補案例也守得住。
- **資源、冪等、寫一半、時間、不可逆:** 這次改動只動顯示字串,沒有碰檔案、鎖、交易或寫入。治理帳只多附加一行,基準線檔的雜湊與備註更新是簽核的一部分,沒有異常。

**本案鏡頭**
- **(a) 驗證紀錄對照程式:**
  - 「覆蓋指紋含守這支檔的測試檔內容」:符合,`scripts/lumos` 的 `_choice_tests_sha`(守的測試雜湊,含測試檔內容)確實被算進覆蓋指紋。
  - 「C# 候選粒度是家節點,多個範圍項連到同一個家就擋」:符合。`_situation_rule_cands_scope` 依範圍項收條款、歸併到頂層上層,多於一條就走 `len(pairs) > 1` 擋下並列出。
  - 「沒有範圍候選時寫頂層」:符合,`st in ("none","no-clause")` 且 `scope` 時回 `parent_via: no-scope`,訊息字面與紀錄一致。
  - 「覆蓋回指過期」的擋下訊息來自 `st == "bad"` 那條。
  - 紀錄第 5 點自己註明「沒有讀程式確認」,這句話誠實,不算寫錯。
- **(b) PITFALL 行與修正一致:** 行裡寫的根因是印條款文字用了「給文法檢查用的正文」,與 `_clause_body_of` 的 docstring 相符。行裡寫的修法是「改用保留反引號內容的那一版」,與 `keep_code=True` 一致。`[test:t_situation_rule_point_parent_csharp]` 存在,格式齊全(出處、根因、test)。

**固定席節點(判定都是不影響)**
- **`lumos-cli-read`、`guard-kill`、`lumos-cli-lifecycle`、`bound-tests-gate`、`測試假綠形態`、`design-loop`:** 這些節點的 INVARIANT 分別是 search 排除 superseded、guard kill 的 rc 優先序與 JSON 純度、re-inject 保留 sentinel 之外內容、綁定測試真跑、還原翻紅釘要有前置斷言、處置閘第五步。這份 diff 只改選擇點寫回畫面印的父條款文字,這些行為都沒被碰到。`測試假綠形態` 要求的前置斷言也成立:新測試在 `rc == 2` / `rc == 0` 之外直接比對輸出字面,走得到被測分支。
- **`pitfalls-code-loop`、`loop-convergence-recording`(RISK):** diff 沒有改到它們管的邏輯,不影響。
- **其餘「超出上限,只列名」的節點:** 沒有對應的改動,不影響。

severity: clean
