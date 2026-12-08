severity: minor

整體判斷:這份設計大體照前兩批的做法走,沒有第二種做法,也沒有跨層直呼。有 5 條 minor 的不對齊,另有 2 條不確定的事項(標 ⚠)交編排者裁。這份只動資料(型錄、規則、樣本)和測試,不動引擎,所以第 1 問沒有可比的層。

**1. 分層與依賴方向:對齊**
- 這份沒有新函式進 `scripts/lumos`。規則進 `api.yml`/`aor.yml`/`uoi.yml`,依類別分檔,跟前兩批同一套。
  - file: `configs/ast-grep/csharp-choice/rules-choice/aor.yml:1`(CS-10 起的算術列放 aor)
  - file: `configs/ast-grep/csharp-choice/rules-choice/uoi.yml:1`
  - file: `configs/ast-grep/csharp-choice/rules-choice/api.yml:6`(CS-19 起的 API 列放 api)
- 新測試的依賴方向跟第二批一致:讀表用既有的 `_cse_tables`,算路徑用既有的 `_csb_paths`、`_csb_kw`、`_csb_marks`、`_csb_segs`,真掃用既有的 `_cse_real_scan`。
  - file: `scripts/test_lumos.py:170646`
  - file: `scripts/test_lumos.py:171891`
  - file: `scripts/test_lumos.py:172019`
  - file: `scripts/test_lumos.py:172169`
  - 新測試的自檢、對自檢的變異、讀表都沒有繞過既有輔助。
- 型錄跟引擎共用 `check.py` 的 `choice_tables`、`choice_pack_problems`,沒有新增另一條讀表路徑。
  - file: `skills/csharp-idioms/checks-catalog.md:5`

**2. 命名與錯誤處理:大致對齊,有 3 條 minor**
- 對齊的部分:
  - 列號連續編到 `CS-76` 到 `CS-120`,前綴不變。
  - 撤號行不新增。file: `skills/csharp-idioms/checks-catalog.md:66`
  - 列文以「問」開頭。
  - 規則 id、`message` 句式、`severity: hint` 跟前兩批一樣。file: `configs/ast-grep/csharp-choice/rules-choice/api.yml:6`
  - 測試的 doc 標籤沿用「[計劃名 S#]」。file: `scripts/test_lumos.py:171946`
  - 樣本的 `// HIT`、`// MISS` 標記格式一致。file: `configs/ast-grep/csharp-choice/samples/choice-batch2.cs:1`、`configs/ast-grep/csharp-choice/samples/choice-batch3.cs:1`
  - 釘住第二批列文與規則段的雜湊,做法同第二批釘第一批。file: `scripts/test_lumos.py:171232`(`_CSB_S5_ROWS`)、`scripts/test_lumos.py:172461`(`_CSC_B2_SEGS`)
- 不對齊 1:型錄出處欄的寫法跟第二批不一樣。
  - 第二批寫「計劃〈實測〉〈開工前硬門〉與驗證筆記「Verification/…」」,見 `skills/csharp-idioms/checks-catalog.md:118`。
  - 第三批 45 列統一寫「2026-12-08 經引擎實跑(探針 choice-b2)」,見 `skills/csharp-idioms/checks-catalog.md:141`。
  - 「choice-b2」是工作樹名,repo 裡指不到。計劃明明有驗證筆記可指。
- 不對齊 2:第三批說明段的位置和切法跟第二批不一樣。
  - 第二批的說明段在撤號行之前,而且拆成「起頭段、跟第一批的分工、已知限制」三段,還帶計劃連結。見 `skills/csharp-idioms/checks-catalog.md:52`、`:54`、`:58`、`:66`。
  - 第三批是撤號行之後的一整段,而且沒有 `[[計劃]]` 連結。見 `skills/csharp-idioms/checks-catalog.md:68`。
  - 檔頭括號的批次順序也是第三批、第一批、第二批,不是時間序。見 `skills/csharp-idioms/checks-catalog.md:3`。
- 不對齊 3:計劃新開了〈裁定紀錄〉這個節名,全部計劃只有這一份用。其他計劃的代裁寫在行內,審後的折回寫在〈審計修正紀錄〉(250 份)。第二批計劃就是這樣。file: `docs/lumos-toolchain-knowledge/Projects/CSharp選擇點第三批_計劃.md:236`、`docs/lumos-toolchain-knowledge/Projects/CSharp型錄與業務選擇點_計劃.md:697`

**3. 第二種做法:大致對齊,有 2 條 minor、2 條 ⚠**
- 不對齊 4:`CS-76` 到 `CS-80` 判「成員名位置」用正向寫法,前兩批用雙重否定。
  - 正向寫法是 `any: [inside member_access_expression field: name, inside member_binding_expression field: name]`。file: `configs/ast-grep/csharp-choice/rules-choice/api.yml:929`
  - 同檔 CS-19、CS-90 等多條用 `inside: not: any:` 的雙重否定,理由寫「同 sbr.yml」。file: `configs/ast-grep/csharp-choice/rules-choice/api.yml:6`
  - 它們的需求不同:CS-76 要「沒被呼叫的屬性」,CS-19 要「被呼叫的方法」。
  - 但檔頭註解寫「規則寫法同上面各列」,實際不是同一種寫法。結構同層,所以判 minor,不判 major。
- 不對齊 5:新測試另寫了 `_csc_line_picks`,逐行掃整份原文,取回 `{行號: 列號}`。file: `scripts/test_lumos.py:172602`
  - 既有的 `_csb_pick` 一次只取一行。file: `scripts/test_lumos.py:171936`
  - 另有 `_cb_points`,以及多個測試裡自己迴圈 `_choice_file_points` 的寫法。file: `scripts/test_lumos.py:157298`、`scripts/test_lumos.py:157684`
  - 輸出形狀不同,所以不算重寫一套,判 minor。
- ⚠ 1:`CS-81`、`CS-82`、`CS-83` 讓開既有列的規則,在 C# 型錄裡是第一次以「靠語法形狀排除」的方式做同級讓位。
  - 前例:第二批的 `CS-53` 讓 `CS-15`、`CS-75` 讓 `CS-59`/`CS-73`,都是結構性排除。file: `skills/csharp-idioms/checks-catalog.md:54`
  - 這次讓位的是條件取反和複合指派,跟前例同方向,但用了「條件那一行以 `)` 或 `{` 結尾」這種文字正則。file: `configs/ast-grep/csharp-choice/rules-choice/uoi.yml:25`
  - 同時 API 類新列照第二批的做法接受「蓋過」較低等級的列,所以三級列讓位、API 列不讓位。計劃有講理由。
  - 我判不準這算兩種做法還是一個原則的兩面,交編排者。
- ⚠ 2:C# 與 Kotlin 同類列的差異。
  - 條件取反 `CS-81` 不收 `&&`、`||` 的運算元,Kotlin 的 `C-17` 收。file: `configs/ast-grep/kotlin-choice/rules-choice/uoi.yml:12`、`configs/ast-grep/kotlin-choice/rules-choice/uoi.yml:26`
  - 這點計劃的 PRIOR-ART 已講理由(那一行一定有 `CS-7`、`CS-8`),算已解釋。
  - 複合指派在 Kotlin 選擇點表沒有對應列(Kotlin 的 `+=` 只出現在情境表,見 `skills/kotlin-idioms/checks-catalog.md:255`),沒有既有做法可對。

**4. 落點合不合理:對齊**
- `lands_in` 寫 `Systems/csharp規則包`,跟第二批一樣。file: `docs/lumos-toolchain-knowledge/Projects/CSharp型錄與業務選擇點_計劃.md:9`
- 這篇已存在,responsibility 寫的就是規則包與型錄,`about_code` 也列了新樣本。file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:8`
- 計劃要補的 WHY、PITFALL 已寫進這篇。file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:90`
- 這篇管 40 支檔、掛 0 份計劃,沒有跟別的計劃搶,也沒有另開節點的理由。
- 第二批計劃 d3 用「一筆指路決策」取代舊條款字面,不改條款、不重簽。這在這個專案的 C# 計劃裡沒有先例可對(grep 沒找到同類),不判不對齊。

不對齊 1(出處欄寫法)
severity: minor
blocking: 否
引句:「整理在 [[Verification/2026-12-08_CSharp選擇點第三批_開工前硬門]]」

不對齊 2(說明段位置與連結)
severity: minor
blocking: 否
引句:「型錄 `skills/csharp-idioms/checks-catalog.md`〈選擇點表〉加 `CS-76` 到 `CS-120`(連號),檔頭列數改 114」

不對齊 3(新節名〈裁定紀錄〉)
severity: minor
blocking: 否
引句:「以下都是編排者依使用者」

不對齊 4(CS-76 到 CS-80 的成員名寫法)
severity: minor
blocking: 否
引句:「規則照類別放:API 類 42 條進 `api.yml`、複合指派 2 條進 `aor.yml`、條件取反 1 條進 `uoi.yml`」

不對齊 5(新測試輔助 `_csc_line_picks`)
severity: minor
blocking: 否
引句:「新增五支(列的形狀、樣本、不引新詞且不動第二批、既有列優先、文件同步)」

不對齊共 5 條,其中 major 0 條

我沒有刪任何暫存,因為沒有建過臨時目錄。
