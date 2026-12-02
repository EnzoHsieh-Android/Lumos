severity: clean

## 世界鏡頭結論(世界-sonnet,r1-A.patch)

沒有「不一致而且會做錯」的發現,所以沒有 `## W` 條目。四個面向各有結論。有兩點偏離通用規格,但計劃已明文決定,我只當記錄,不標發現。

### ① SDD 工具怎麼判覆蓋與孤兒
- Spec Kit 的 `/speckit.analyze` 是唯讀檢查。它報兩個方向:沒有任何任務的需求(覆蓋表有 "Has Task?" 欄,另算 Coverage %),以及沒對應到需求的任務(Unmapped Tasks)。
- 這次的做法與它同形。範圍項沒條款會擋,新計劃擋、舊計劃只提醒。沒有 `[scope:]` 的條款算孤兒(`orphans`)。寫歪或錯位的標記一律印 ⚠。這比 Spec Kit 嚴:Spec Kit 只提醒,這裡新計劃會擋。
- 我只讀到官方 reference 頁和第三方鏡像,沒讀到官方 `templates/commands/analyze.md` 原文。「反向孤兒」這部分是來自鏡像的描述,我沒有官方原文佐證。
- Kiro 的 `_Requirements:_` 與 BMAD 的 covers 我沒查到一手資料,不下結論。
- 出處:
  - https://www.mintlify.com/github/spec-kit/commands/analyze
  - https://github.github.com/spec-kit/reference/agentic-sdd.html
  - https://learn.microsoft.com/en-us/training/modules/spec-driven-development-github-spec-kit-enterprise-developers/3-examine-github-spec-kit

### ② 需求追溯矩陣
- 這次只是「條款 → 範圍項」的單向 `[scope:N]` 加 `spec-trace` 印出,再加孤兒偵測。孤兒偵測補了反向。
- 生效日 `_SCOPE_COVER_SINCE` 之後的計劃才擋、舊的只提醒,符合漸進導入的慣例。
- 我沒有實際查 NASA SWEHB 或 DO-178C 原文,這一面不下定論。

### ③ CommonMark 對照 `_scope_items` 與只剝看得見位置
我讀到的 CommonMark 0.31.2 原文:
- 有序清單標記是「1–9 位阿拉伯數字,後接 `.` 或 `)`」。
- 清單項可前置最多三個空格縮排。
- HTML 註解區塊「以 `<!--` 開頭,在含 `-->` 的行結束」。
- 行內程式碼(code span)那節我沒讀到,不下結論。

實作的 `_SCOPE_ITEM_RE = [0-9]{1,3}\.\s`,且要求不縮排。它與規格有三處差別:
1. 不認 `1)` 寫法。
2. 不認前置 1 到 3 個空格的頂層項。
3. 位數上限是 3,不是 9。

這三處是計劃〈範圍〉寫明的決定(註解寫「行首(不縮排)半形數字加半形句點加空白」),不是疏忽。後果是計劃若用 `1)` 或縮排 1 到 3 格寫範圍項,會被當成沒有範圍項,而不是被誤判。在這個中文單人使用情境,這最多是漏擋。我給不出具體的做錯場景,所以不列發現。

HTML 註解是先用 `_plan_sources_uncomment` 剝掉再分節,方向與規格一致。

### ④ Python `re` 的回溯與線性時間
- `_SCOPE_TAG_RE` 與 `_NOCLAUSE_TAG_RE` 是「固定字面 + `[^\[\]\n]*` + `\]`」。字元類排除了起始與結尾的括號,所以不會巢狀量詞、也沒有交替分支。
- 沒收尾的 `[scope:` 會在下一個 `[` 或換行就失敗。每個起點的掃描長度受限於下一個括號,整體對輸入長度是線性的。
- `_SCOPE_MARK_VARIANT_RE` 的 `[\[［【]\s*(scope|noclause)\s*[:：=]` 只在字面起點附近嘗試,沒有災難性回溯。`_scope_mark_variants` 再用 `rx.match(text, mm.start())` 驗同一位置,也是線性。
- 我沒有實際用大型輸入計時,結論只靠正規式形狀推得。
- Python `re` 本身沒有線性時間保證,但這兩支的形狀不會觸發指數回溯。

最嚴重 severity:clean;blocking 共 0 條
