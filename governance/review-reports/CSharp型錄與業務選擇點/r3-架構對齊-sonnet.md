severity: minor

我只讀了檔案,沒有建任何臨時目錄,所以不用跑刪除指令。

## 第 1 問:分層與依賴方向 —— 對齊

- **規則**:Kotlin 的業務列全進 `api.yml`(51 條 `C-` 規則在 `configs/ast-grep/kotlin-choice/rules-choice/api.yml`,SBR 類 1 條在 `sbr.yml`)。C# 第一批也是依類別分檔(`csharp規則包.md:47`)。計劃範圍 1 把 24 條 API 列放 `api.yml`、3 條 SBR 列放 `sbr.yml`,同一個做法。
- **樣本**:Kotlin 每批一支(`choice-batch2.kt`、`choice-batch3.kt`、`choice-batch5.kt`),C# 新增 `choice-batch2.cs`,命名對得上。
- **讀表入口**:選擇點表走 `check.py` 的 `choice_tables`(`check.py:1550`、`section_table` 在 `:241`),情境決策表走 `dt_table`(`:286`)。兩者都是計劃沿用的現成程式,沒有另寫讀表。
- **引擎入口**:測試呼叫單檔列點那一層 `_choice_file_points`,Kotlin 的 `t_choice_points_batch5_stable` 也這樣用(`scripts/test_lumos.py:154026`)。
- **接閘**:情境題閘只讀 Kotlin 型錄(`scripts/lumos:43642` 的 `_KT_CATALOG_REL`、`:43675` 的載入),`棧別提問表態閘.md:163` 也這樣寫。計劃說「C# 的表不接閘」跟程式相符。
- **有沒有繞過**:沒有繞過自檢或引擎入口。

## 第 2 問:命名與格式 —— 大致對齊,有 4 條小差異

對齊的部分:

- 列號 `CS-48` 起接在第一批後面,規則 id 等於列號(同 Kotlin)。
- 類別和錨點都用共用詞表,計劃也寫明不加新詞。
- 規則的 severity 一律 `hint`,樣本標記是 `// HIT CS-n` / `// MISS CS-n`(`api.cs` 同款)。
- 驗證筆記名 `Verification/2026-12-06_…` 帶日期前綴,跟既有 354 篇一致。
- `.bundle` 放在卷證下有先例(`governance/review-reports/code-carrier-quote-preflight/*.bundle`)。

不對齊的見下面第 4、5、6、7 條。

⚠ 交編排者,不計入條數:`CS-57` 是從沒進過主線的列,卻用「已撤列號」留空號。Kotlin 的撤號行至今都是 `(無)`(`skills/kotlin-idioms/checks-catalog.md:1681`),沒有鄰居可對。計劃另有第二批計劃範圍 4 的守衛撐著,我判不了這樣用算不算偏離。

## 第 3 問:有沒有第二種做法 —— 結構對齊,有 3 條小差異

情境決策表本身對齊:

- 表頭八欄原字照搬,對得上 `check.py:105` 的 `_DT_HEADER` 和 Kotlin 型錄的表頭(`skills/kotlin-idioms/checks-catalog.md:742`)。
- 讀表程式同一支,列號從 `D-1` 連號,不接閘。
- 觸發字和證據樣式全寫 `(無)` 在 Kotlin 有先例:`D-2`(`checks-catalog.md:745`)和 `D-20` 都是這樣,型錄統計也有 15 列兩段都 `(無)`(`:1653`)。

沒有發現 major 級的第二種做法。小差異是第 1、2、3 條。⚠ 一條放在第 3 條裡:`D-` 前綴與 Kotlin 共用,但 `dt_table` 寫死前綴,判不了。

## 第 4 問:落點 —— 對齊

- `Systems/csharp規則包.md` 共 70 行,責任是 C# 規則包、型錄內容與列號(`:6`),`about_code` 已列型錄和 `SKILL.md`(`:9-10`)。
- 型錄加列、新樣本進這篇的 `about_code`、responsibility 補一句,都在它的責任範圍內。
- 讀表程式屬於 `kotlin規則包`,情境題閘屬於 `棧別提問表態閘`,計劃沒有動它們。
- 不用另開一篇。`lands_in` 只列這一篇合理。

## 1. 情境決策表的對應欄方向跟 Kotlin 相反

severity: minor
blocking: 否 — 欄位和結構都在,只是互指的方向跟鄰居不同,不會讓人讀不懂
引句:「對應檢查寫相關的 `CS-` 列號或 csharp-idioms 的 `R` 條號,沒有寫 —」
file: `/Users/enzo/harness/lumos-csharp-l2b/governance/review-reports/CSharp型錄與業務選擇點/r3-snapshot.md:261`
file: `/Users/enzo/harness/lumos-csharp-l2b/skills/kotlin-idioms/checks-catalog.md:1683`

- **Kotlin 的方向**:選擇點列在「對應決策表」欄指向 `D-` 列。例如 `C-38 => D-8、D-9`、`C-46 => D-4`、`C-54 => D-11`。`D-` 列的「對應檢查」只指主表規則(`API-1`、`FLOW-1` 這類),我掃了 `D-1` 到 `D-60` 的該欄,沒有一格寫 `C-n`。
- **計劃的做法**:相反。`D-` 列的對應檢查寫 `CS-` 列號,而選擇點表的「對應決策表」整欄鎖死 `—`(條款 S12,快照第 537 行)。
- **後果**:Kotlin 型錄有「重疊的成員用列號互指」的規則(`checks-catalog.md:1662`)。`CS-69` 對 `D-10`、`CS-54`/`CS-55`/`CS-56` 對 `D-13`/`D-14`、`CS-70` 到 `CS-72` 對 `D-8` 都有重疊,計劃一個都不互指。
- **能否解析**:`dt_table` 的 `check_refs` 只認 `_MAIN_TOPICS` 前綴(`check.py:102`),`CS-` 和 `R` 條號它都解析不到。
- 計劃有寫「互指留到接閘時」,是有意延後,但以後接閘要改方向。

## 2. 指路句放進〈審查鏡頭〉並改了鏡頭原句,Kotlin 沒這樣做

severity: minor
blocking: 否 — 指路方式不同,不影響表本身怎麼讀
引句:「`skills/csharp-idioms/SKILL.md`〈審查鏡頭〉加一段,指到型錄〈選擇點表〉的 `CS-48` 起與〈情境決策表〉`D-1` 到 `D-16`(範圍 6)」
file: `/Users/enzo/harness/lumos-csharp-l2b/governance/review-reports/CSharp型錄與業務選擇點/r3-snapshot.md:268`
file: `/Users/enzo/harness/lumos-csharp-l2b/skills/kotlin-idioms/SKILL.md:8`
file: `/Users/enzo/harness/lumos-csharp-l2b/skills/kotlin-idioms/SKILL.md:243`

- **Kotlin**:`SKILL.md` 開頭第 8 行叫人「先看型錄裡的〈情境決策表〉一節」。〈審查鏡頭〉只認 R 條號(`:243`),沒提 `D-`。
- **計劃**:改在〈審查鏡頭〉加一段,還要把鏡頭原句改成也接受 `D-` 列號。
- 這等於 C# 的〈審查鏡頭〉比 Kotlin 多一種引用格式,日後兩份鏡頭會不一樣。
- C# 的 `SKILL.md` 目前開頭(第 1 到 12 行)沒有指向型錄的句子,指路句放開頭或放鏡頭都可以,但該跟 Kotlin 選同一處。

## 3. `D-` 前綴與 Kotlin 共用,跟 C# 既有「前綴不重疊」的立場不同

severity: minor
blocking: 否 — 前綴由讀表程式寫死,沒有更好的選項,但撤除條件的計數會被汙染
引句:「列號 `D-1` 到 `D-16` 連號」
file: `/Users/enzo/harness/lumos-csharp-l2b/governance/review-reports/CSharp型錄與業務選擇點/r3-snapshot.md:260`
file: `/Users/enzo/harness/lumos-csharp-l2b/docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:34`
file: `/Users/enzo/harness/lumos-csharp-l2b/configs/ast-grep/kotlin-android/check.py:238`

- **既有立場**:`csharp規則包.md:34` 寫明選擇點用 `CS-`/`CA-`,跟 Kotlin 的 `C-`/`A-` 不重疊,理由是依列號統計不要併成同一列。
- **計劃的做法**:情境決策表直接用 `D-1` 到 `D-16`,跟 Kotlin 的 `D-1` 到 `D-60` 撞號。
- **撞號的實際影響**:計劃自己的 RETIRE-IF(範圍 6)要數席報告引用 `D-` 列號的次數。在同時有 Kotlin 和 C# 的消費專案,Kotlin 的引用會混進來。
- **為什麼前綴沒得換**:`check.py:238` 的 `_DT_ROW_RE` 寫死 `D-\d+`,不改 `check.py` 就換不了。
- ⚠ 交編排者:這是「讀表程式寫死前綴」造成的取捨,我判不準算不算偏離。

## 4. 情境決策表在型錄裡的位置、停用寫法、統計行都沒交代

severity: minor
blocking: 否 — 計劃缺的是三處落筆細節,不是做法衝突
引句:「新增〈情境決策表〉一節,表頭照 Kotlin 八欄原字」
file: `/Users/enzo/harness/lumos-csharp-l2b/governance/review-reports/CSharp型錄與業務選擇點/r3-snapshot.md:260`
file: `/Users/enzo/harness/lumos-csharp-l2b/skills/kotlin-idioms/checks-catalog.md:736`
file: `/Users/enzo/harness/lumos-csharp-l2b/skills/kotlin-idioms/checks-catalog.md:740`
file: `/Users/enzo/harness/lumos-csharp-l2b/skills/kotlin-idioms/checks-catalog.md:1653`

- **位置**:Kotlin 的〈情境決策表〉在 `:736`,在選擇點表(`:1658`)和乾節點規則之前。C# 型錄現在是選擇點表(`:7`)、乾節點規則(`:77`),計劃沒說新節放哪。因為 `_section` 切到下一個 `## ` 為止,放哪裡讀得出來,但「跟 Kotlin 同一個位置」這句話沒落實到順序。
- **停用寫法**:Kotlin 規定「列編號只准往後加,刪列時在情境欄標(停用)留著」(`:740`)。`dt_table` 也硬要 `D-1` 連號(`check.py:309`)。計劃只寫整節刪除(〈回退〉單獨退情境題),沒寫單列要怎麼退。
- **統計行**:Kotlin 手寫維護「情境決策表列數:60」(`:1653`)。計劃只說檔頭的表數改成三張,沒提列數統計行。

## 5. 第二批分段標題少了日(日期只到月)

severity: minor
blocking: 否 — 純格式,條款 S1 只比開頭字樣
引句:「段內寫明業務寫法 `CS-48` 到 `CS-75` 共 27 列(`CS-57` 空號);不出現 `CS-76`」
file: `/Users/enzo/harness/lumos-csharp-l2b/governance/review-reports/CSharp型錄與業務選擇點/r3-snapshot.md:228`
file: `/Users/enzo/harness/lumos-csharp-l2b/skills/kotlin-idioms/checks-catalog.md:1665`

- Kotlin 的分段標題帶完整日期,例如「第二批(C-32 起,2026-11-17,[[…]])」,第五批是 2026-12-01。
- 計劃寫「第二批(`CS-48` 起,2026-12,[[…]])」,只有年月,少一個日。

## 6. S5「第一批沒被動到」改用 git 歷史當基準,Kotlin 用釘在測試檔的常數

severity: minor
blocking: 否 — 守的東西不完全一樣(列文與規則字面對挑法結果),CI 也抓得到完整歷史,只是做法不同
引句:「基準是前半合進主線的那個提交(`git show <那個提交>:<檔>` 取出舊版)」
file: `/Users/enzo/harness/lumos-csharp-l2b/governance/review-reports/CSharp型錄與業務選擇點/r3-snapshot.md:244`
file: `/Users/enzo/harness/lumos-csharp-l2b/scripts/test_lumos.py:153951`
file: `/Users/enzo/harness/lumos-csharp-l2b/scripts/test_lumos.py:152644`

- **Kotlin**:每批用一個 `_CBn_S7_PIN` 常數釘住加入前的結果(`_CB2_S7_PIN`、`_CB3_S7_PIN`、`_CB5_S7_PIN`),是「實作第一步跑一次、釘進測試檔」。
- **計劃**:S5 的基準不是釘值,而是執行時用 `git show` 從前半合併提交取舊檔再逐段比對。
- **兩種做法的差別**:Kotlin 的釘值守的是挑法結果,C# 的 S5 守的是列文和規則字面,所以不算完全重複。但「怎麼固定舊狀態」變成兩套:C# 第三批要選釘值還是 git 基準。
- CI 的 checkout 是 `fetch-depth: 0`(`.github/workflows/ci.yml:32`),所以技術上可行。

## 7. 樣本分段註解用的是「不使用」的原檔名

severity: minor
blocking: 否 — 只是樣本檔內的註解寫法
引句:「依原檔分段、每段開頭一行註解寫原檔名」
file: `/Users/enzo/harness/lumos-csharp-l2b/governance/review-reports/CSharp型錄與業務選擇點/r3-snapshot.md:222`
file: `/Users/enzo/harness/lumos-csharp-l2b/configs/ast-grep/kotlin-choice/samples/choice-batch5.kt:1`

- Kotlin 的批次樣本只有一段檔頭註解,講這批計劃、為什麼不插進既有樣本、HIT 標在哪一行,沒有依原檔切段。
- 計劃要求一支檔裡分六段,每段開頭寫 `ef`、`rs`、`au`、`mt`、`tx`、`cc` 這幾個原檔名。但同一段計劃又寫明這六支檔名「不用」(範圍 1,快照第 221 行)。
- 結果是註解指著一批不存在的檔,未來的人要翻 w44 差異才知道那是什麼。

不對齊共 7 條,其中 major 0 條。

主要涉及的路徑:

- `/Users/enzo/harness/lumos-csharp-l2b/governance/review-reports/CSharp型錄與業務選擇點/r3-snapshot.md`
- `/Users/enzo/harness/lumos-csharp-l2b/skills/kotlin-idioms/checks-catalog.md`
- `/Users/enzo/harness/lumos-csharp-l2b/skills/csharp-idioms/checks-catalog.md`
- `/Users/enzo/harness/lumos-csharp-l2b/configs/ast-grep/kotlin-android/check.py`
- `/Users/enzo/harness/lumos-csharp-l2b/docs/lumos-toolchain-knowledge/Systems/csharp規則包.md`
