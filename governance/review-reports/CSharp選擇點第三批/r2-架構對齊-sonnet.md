severity: minor

整體判斷：第 2 輪修補沒有引入第二種做法，也沒有跨層直呼。上一輪 5 條 minor 裡，出處欄、說明段位置與切法、檔頭批次順序、〈裁定紀錄〉節名、成員名寫法的檔頭註解都修對了，d4 也補了。新增的 S9、S10 測試與輔助大多重用既有的。這輪另有 3 條 minor，以及 3 件我判成對齊的事項附在後面。

**1. 分層與依賴方向：對齊**
- 這份仍沒有新函式進 `scripts/lumos`。規則照類別分檔：CS-76 到 CS-80、CS-92、CS-93、CS-96、CS-118、CS-119 在 api.yml，複合指派在 aor.yml，條件取反在 uoi.yml。型錄與規則包仍共用 `check.py` 讀表，沒有另一條讀表路徑。
  - file: `configs/ast-grep/csharp-choice/rules-choice/api.yml:918`
  - file: `configs/ast-grep/csharp-choice/rules-choice/aor.yml:57`
  - file: `configs/ast-grep/csharp-choice/rules-choice/uoi.yml:14`
- S9 的 `t_cs_choice_b3_candidates` 重用既有的 `_cse_tables`、`_csb_marks`、`_cse_real_scan`、`_cse_cands`。
  - file: `scripts/test_lumos.py:170646`、`scripts/test_lumos.py:170661`、`scripts/test_lumos.py:170681`、`scripts/test_lumos.py:172017`
- S10 的 `t_cs_choice_b3_deep_nesting_scan` 沿用既有的暫存目錄慣例 `tempfile.mkdtemp(prefix="gctl-…")` 加 `_ck_cleanup`、`_ktpack_sg`、`_SrcOnly`。
- 新輔助 `_csc_sg_cost` 自己呼叫 `sg scan --filter … --json=stream`，沒有走 `m._choice_scan`。這不算跨層：引擎的掃描入口沒有「只跑單一規則並量時間」的功能，既有測試裡也沒有量時間的輔助，Kotlin 那邊同類測試也是直接 `subprocess.run([sg, "scan", …])`。
  - file: `scripts/test_lumos.py:157313`、`scripts/test_lumos.py:158570`

**2. 命名與錯誤處理：大致對齊，有 1 條 minor**
- 對齊的部分：
  - 型錄出處欄改成「驗證筆記「Verification/…」」，跟第二批 CS-60 到 CS-65 同寫法。file: `skills/csharp-idioms/checks-catalog.md:118`、`skills/csharp-idioms/checks-catalog.md:141`
  - 說明段改成三段，位置在撤號行之前，檔頭批次改成時間序。
  - 〈裁定紀錄〉併進〈審計修正紀錄〉。
  - d4 照 d3 的 `content / id / context / why_chosen / decided / valid` 欄位補，沒有改 d3 原文。file: `docs/lumos-toolchain-knowledge/Projects/CSharp型錄與業務選擇點_計劃.md:47`
  - 測試 docstring 的 `[計劃名 S#]`、規則 id、`message` 句式都沿用。
- 不對齊 1：CS-96 新加的「接收者限 Math、decimal、Decimal」，註解寫「寫法同本檔其他限定型別名的列」，實際寫法不同。
  - 本檔既有的限定型別名列（CS-41、CS-61 等）是 `not: inside: not: kind: member_access_expression regex '^…\.…$'`，對整個成員存取的原文下正則。file: `configs/ast-grep/csharp-choice/rules-choice/api.yml:301`、`configs/ast-grep/csharp-choice/rules-choice/api.yml:745`
  - 新寫法是在規則頂層加 `inside: member_access_expression field: name has: {field: expression, regex}`，在本檔沒有先例。
  - 結構同層、功能相同，所以只判 minor。
  - 修法：照 CS-41 的寫法，或把註解改成照實講不同。
severity: minor
  - blocking: 否
  - 引句:「`CS-96` 限定接收者;`CS-76` 到 `CS-80` 不收直接當帶捨入模式的 `Math.Round` 引數的」

**3. 第二種做法：大致對齊，有 2 條 minor、3 件已判對齊**
- 不對齊 2：同一種形狀（列舉成員寫在 switch 標籤上、兄弟成員也在同一個 switch）在 C# 規則包裡有兩種處置。
  - 第一、二批的 CS-41 到 CS-44、CS-61 到 CS-63、CS-75 不排除，記成已知限制「壞法編不過交人」。file: `skills/csharp-idioms/checks-catalog.md:62`
  - 第三批的 CS-118、CS-119 改在規則裡排除（`stopBy: end` 加 `constant_pattern`，再對整個 switch 原文下正則）。file: `configs/ast-grep/csharp-choice/rules-choice/api.yml:1786`、`configs/ast-grep/csharp-choice/rules-choice/api.yml:1818`
  - 計劃〈不做〉的理由是「這幾種的寫法固定、規則認得出來」，但這個理由同樣適用於舊的 7 列。
  - 計劃和型錄都沒講為什麼舊列不一起改。舊列的規則段被 `_CSC_B2_SEGS` 的雜湊釘住，推測是為了不動已簽核的第二批，但這點沒寫出來。
  - 後果：下一個接手的人會不知道新增列舉成員列時該排除還是只列已知限制。結構相同（都是 `not inside` 排除），所以判 minor，不判 major。
  - 修法：在型錄已知限制段或計劃補一句理由，或把它列為舊列的回頭條件。
severity: minor
  - blocking: 否
  - 引句:「最小解是只列進已知限制。不夠:這幾種的寫法固定、規則認得出來」
- 不對齊 3：樣本 `choice-batch3.cs` 檔尾接了一整段「設計審第一輪補的形狀(2026-12-08)」的審查輪次標題，把過程紀錄放進樣本檔。
  - 第二批樣本只有檔頭一段說明，帶計劃連結與條款編號，沒有輪次敘述。file: `configs/ast-grep/csharp-choice/samples/choice-batch2.cs:1`
  - 第三批的檔頭沒有 `[[計劃]]` 連結。file: `configs/ast-grep/csharp-choice/samples/choice-batch3.cs:1`、`configs/ast-grep/csharp-choice/samples/choice-batch3.cs:219`
  - 這份專案的筆記規則是過程紀錄不寫進筆記，留在 git 與卷證。樣本檔不是筆記，所以只判 minor。
  - 修法：把標題改成講形狀（事件接線、迴圈游標、已知行為）。
severity: minor
  - blocking: 否
  - 引句:「探針沒有涵蓋、設計審第一輪用 .NET 9 建置查到的編不過形狀」
- 已判對齊的三件：
  - CS-81 的 `not: not: inside` 雙層否定是這個專案第一次出現，但計劃有講理由（避免語法樹工具把整串原文附成次要標籤），測試也釘住。file: `configs/ast-grep/csharp-choice/rules-choice/uoi.yml:35`
  - aor.yml 用 `$A`、`$B`、`$EVENT`、`$HANDLER` 這種在 `has` 和 `inside` 之間共用的變數，csharp-choice 包裡沒有，但 Kotlin 規則包有先例。file: `configs/ast-grep/kotlin-android/rules/coroutines.yml:123`、`configs/ast-grep/kotlin-android/rules/api.yml:133`
  - 上一輪的 `_csc_line_picks`、`_csc_old_only` 沒有再動。

**4. 落點合不合理：對齊**
- `lands_in` 還是 `Systems/csharp規則包`，沒有新增落點。這篇存在，管 40 支檔、掛 0 份計劃，責任範圍就是規則包與型錄。新增的 WHY、PITFALL 都寫進這篇，沒有另開節點的理由。file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:88`
- 第二批計劃補 d4 的做法符合只增不改，而且指回 d3。
- 開工前硬門驗證筆記照第二批的 `Verification/2026-12-08_…` 命名。

不對齊共 3 條,其中 major 0 條

我沒有建臨時目錄、沒有刪任何暫存，也沒有跑任何寫入類指令。
