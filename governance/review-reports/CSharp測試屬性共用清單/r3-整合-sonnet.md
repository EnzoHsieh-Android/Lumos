severity: minor

整合與證據鏡頭,r3 快照 + r3-delta.patch。我把改 `TEST_METHOD_RE` 與 `comment_strip` 之後會跟著變的讀者找過一輪,結果是 6 條 minor、0 條 blocking。計劃明列的讀者(`discover_test_methods`、`_platform_name_files`、`_lens_fallback`、`_anchor_migration_hint`)的現況描述都對得上程式。代裁項沒有再報「沒裁」。

下面的程式行號都是 cdd0f361d(選擇點批)的 `scripts/lumos`,比對與總綱的行號是工作樹裡的檔案。

1. 同步清單漏列走 `methods_for` / `discover_test_methods` 的下游讀者
severity: minor
blocking: 否 — 行為變化是計劃要的方向(NUnit、MSTest 終於認得),缺的是讀者清單與守它的測試列,實作者不會因此做出壞系統。
引句:「也讀 `comment_strip` 加 `method_re` 的讀者,改完要一起看」
- 清單只收「直接讀 `method_re` 與 `comment_strip`」的函式。但規格閘留痕推送閘、`spec-trace`、修正關卡的 `tests-exist`、dispatch-lens 的綁定測試徽章,都經 `methods_for` 取同一份集合,行為會跟著變。
- 規格閘留痕推送閘的變化最大:
  - 現況是 NUnit 或 MSTest 綁定的測試,在已完成的計劃留痕裡被判 `dangling`,走 `done and gone` 那支,只記一句「留痕裡的測試找不到」,不擋、不跑。
  - 改後同一批測試變 `real`,會被 `_spec_gate_judge_items` 真跑,可能紅、可能 `unproven`,進而擋推送。
- 預期值表沒有這條的列,〈回退〉第 4 步的發布說明也只講綁定測試閘。
- file: `scripts/lumos:17938-17947`(留痕 items 只分 real / dangling)
- file: `scripts/lumos:16808`(規格閘 `ritems` 也只分 real / dangling)
- file: `scripts/lumos:78265-78285`(`_classify_test_refs`)
- file: `scripts/lumos:24897`(fix-check 的 tests-exist)
- file: `scripts/lumos:75667`(`_LENS_BADGE`)
- 我查過但判定不受影響的讀者:
  - `_loose_declared_methods`(`scripts/lumos:6926`)只在 `pattern` 以 `^` 開頭時分流,C# 不是,沿用 `discover_test_methods`。
  - `_redbase_row_reason`(`scripts/lumos:15983`)只收 `.kt`/`.java`。
  - `_raw_test_titles`(`scripts/lumos:79152`)只在字串標題型 profile 走到,C# 的 `name_filter` 是 `ident`,不會進。
  - `_testmap_is_test`(`scripts/lumos:71914`)純看路徑,不用方法正則。

2. `attr_hint` 的出口提示只印在 `doctor`,真正擋人的推送閘不印
severity: minor
blocking: 否 — 擋人的行為本身正確,缺的是出口提示。出口在發布說明與 `doctor` 還找得到。
引句:「出口是專案自設 `test.method_regex`,`attr_hint` 在偽證據訊息裡點出這個出口」
- 〈實務隱患〉與範圍 2 的說明字樣都把 `attr_hint` 當成自訂屬性使用者的出口提示,聲稱「出口提示正好印給這種情形」。
- 實際只有 `cmd_doctor`(`scripts/lumos:2499-2505`)讀 `attr_hint`。
- 推送閘走 `_run_bound_tests`,對 `fake` 只印「綁的名字不是真的測試方法(偽證據)」,不帶 `attr_hint`。
- 所以會被擋的自訂屬性使用者,在 pre-push 看不到 `test.method_regex` 這條出口,要等跑 `doctor` 才看得到。
- file: `scripts/lumos:79199-79202`
- file: `scripts/lumos:2499`

3. 範圍 3 要改已凍結的 `slim/` 鏡像,沒提凍結,也沒提釘住它的測試
severity: minor
blocking: 否 — 實作者照做不會讓測試壞,但會改一份官方明寫「不要改」的目錄。
引句:「`skills/lumos-project-notes/reference.md` 與 `slim/skills/lumos-project-notes/reference.md` 講 doctor Check T 對到 `[Fact]/[Theory]/[SkippableFact]` 方法那句,補上 NUnit、MSTest 的屬性」
- `slim/FROZEN.md` 寫明 2026-08-20 起凍結,「改這裡不會讓任何使用者拿到」,「要動精簡版,去那個 repo 直接改,不要改這裡」。
- 該檔還被 `t_slim_skill_reference_scan_assertions` 用(檔名、行號、token、form)四元組釘住。原地改句子不動行號,但只要拆行或加新的指令字樣,就會被判成「非預期」。
- 〈回退〉第 3 步的「兩份 `reference.md` 改回」也連帶改這份。
- 計劃應該明寫兩件事之一:不改 `slim`,或改 `slim` 時要過那支測試。
- file: `slim/FROZEN.md:1`
- file: `scripts/test_lumos.py:45081`
- file: `slim/skills/lumos-project-notes/reference.md:218`

4. 「從常數組出」與比對計劃寫出的 `git grep -E` 全文對不上
severity: minor
blocking: 否 — 兩者都是預篩,寬一點無妨,但 S5 要驗的東西沒定義清楚。
引句:「名字部分在執行時從 `_CS_TEST_ATTR_NAMES` 組出、不在程式裡寫死;可以比清單寬、不得比清單窄」
- `_CS_TEST_ATTR_NAMES` 含 `SkippableFact`(範圍 1 第一點)。
- 比對那份(這輪一起改的句子)寫出的「組出後的全文」是 `(Fact|Theory|Test|TestCase|TestCaseSource|TestMethod|DataTestMethod)`,少了 `SkippableFact`。
- 那段全文實際上靠 `[[:alnum:]_]*` 前綴吃掉 `Fact` / `Theory` 結尾的名字,不是靠常數。
- S5 要「驗從常數組出的 `git grep -E` 基底名樣式」:
  - 逐字比那段全文,會因為少 `SkippableFact` 而紅;
  - 比常數,全文又不是從常數組出的。
- 應二選一:全文照常數補上 `SkippableFact`,或寫明預篩是常數的超集,S5 只斷言「不窄於常數」。
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md:83`

5. `_cs_test_attr_pattern()` 沒有「額外名字」的入口,比對那半的自訂屬性會逼出手抄邊界規則
severity: minor
blocking: 否 — 比對那份落地時可補參數,但現在不寫就會留下分岔的口子。
引句:「兩個讀者都呼叫 `_cs_test_attr_pattern()` 組出自己的正則,不各自手寫規則、不各抄一份名字」
- 計劃把官方名後的邊界(只可接 `Attribute`、`(`、`]`、`,`、空白)和命名空間前綴寫進這個無參數的函式。
- 比對那半要判的是「基本清單加第 1 步找到的自訂屬性」(比對計劃第 3 步)。自訂屬性名(例如 `STATestMethod`)也需要同一套邊界與 `Attribute` 尾規則。
- 函式簽章沒有放額外名字的位置。比對那半只好自己手抄邊界,正是這份要避免的分岔;不然就得在這份落地後再改簽章與 S5。
- 另外,函式回傳的邊界是消耗字元還是前瞻也沒定。逗號合併鏈與收尾的 `]` 都需要邊界不被吃掉。

6. 與總綱對同一件事的稱呼不一致
severity: minor
blocking: 否 — 只是文字不同步,不影響這份的實作。
引句:「會讓 NUnit、MSTest 專案綁的測試一律被擋(判偽證據;」
- 這份(r2 起)把 NUnit、MSTest 現況的失敗類型改成偽證據,對得上 `scripts/lumos:2499-2505` 的程式。
- 但這份拿來當根據的總綱〈要人裁〉第 11 項與第 18 項,仍寫「會判懸空」「期間綁的全部懸空被擋」。
- 同一事實兩處說法不同。第 11 項與第 18 項要跟著改,否則讀者追到出處會看到相反的話。
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試守衛_計劃.md:122`
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試守衛_計劃.md:129`

## 風險類

- **金流**:無。只改測試名的存在性判斷與剝註解方式,不碰扣款。排除理由成立。
- **對外送出**:無。只讀工作樹的測試檔。
- **不可逆**:改成「可退,但回退要等下一版」的寫法合理。release 線只前滾,這點與程式無關。
- **守衛面(綁定測試閘)**:
  - 偽證據方向(收到假測試):`csharp+strings`、名字後邊界、括號配對跳過,三者合起來可擋 `[Test.Slow]`、`[Category(Test.Slow)]`、字串內的假方法。
  - 漏認方向:「已知限制」都落在擋下那一側。
  - 缺口只有第 1、2 條:下游讀者清單,以及擋人時看不到出口提示。
- **效能**:不在我的鏡頭。我只順手量了剝法本身的速度。六個語料倉庫全部 `.cs` 走一遍,`csharp+strings` 約是 `c-style` 的 4 倍,但最大的 Sonarr(3013 檔,9.1 MB)也只要 0.19 秒。

## 證據核對

- 我從六個語料倉庫實測了計劃引用的數字:
  - 測試屬性後最長屬性鏈 86 行(計劃寫 87)。
  - 單行最長 840 字元(計劃寫 824,我的統計口徑含所有以 `[` 開頭的行)。
  - 預處理指令行最長 214 字元。
  - 只有 msal-dotnet 有 CRLF 檔(64 個)。
  - 計劃的下限(鏈 128、本體 1000、指令行 400)都蓋得住。
- 我把選擇點批的 `_cs_strip_spans` 複製到暫存區,對六個倉庫做差異比對:舊正則加 `c-style` 對新剝法,沒有任何舊接受的方法被丟掉。npgsql `RangeTests.cs` 多收到 4 個,原因是 `[TestCase("(0,1]")]` 這種字串內含 `]` 的屬性,與計劃預期一致。
- 計劃沒有「舊接受集合不得被新剝法縮小」的回歸守衛,只有合成輸入的 S1、S6 列。這是機械可補的缺口,但我找不到實際失敗場景,所以沒列成 finding。

## 各節結論

- 摘要、白話、為什麼、PRIOR-ART:已讀,無 finding。
- 現況表:八列都對上程式。
- 範圍 1、範圍 2:見第 2、4、5 條。
- 範圍 3:見第 3 條。
- 落地順序、不做:已讀,無 finding。依賴項與兩個兄弟計劃的順序一致,REVISIT 指向的 `configs/ast-grep/csharp-choice/rules-choice/api.yml` 在 cdd0f361d 裡存在。
- 實務隱患:已讀,無額外 finding。
- 用詞、依據來源:見第 6 條。
- 驗收條款、預期值表:方法名逐列不重複,範圍標記與 noclause 完整。
- 回退:已讀,無 finding。
- 原計劃條款對照、審計修正紀錄:已讀,無 finding。

最嚴重 minor,blocking 共 0 條。

暫存目錄 `/tmp/lumos-seat-work/CSharp測試屬性共用清單/整合-sonnet` 已照派工詞的字面指令刪除。
