severity: major

三個月後接手、用消費專案開發者的角度審這份第 2 輪設計。已讀完整份快照,也對落地內容做了實跑。

**整體結果**
- `-k cs_choice_b3` 241 過 0 敗。
- 七支被改期望的既有測試(`cs_choice_lang_table`、`catalog`、`biz_rows`、`biz_samples`、`biz_no_new`、`situations_content_only`)各自重跑,全過。
- 完整的 `cs_choice` 整組 73 支沒跑。
- 我在臨時副本上把規則與型錄改壞 10 處,新測試都紅:
  - `CS-97` 候選改 `Single`。
  - 拿掉 `IsEnabled` 一族的排除。
  - 拿掉 `disposing` 的排除。
  - `CS-82`、`CS-83` 各拿掉迴圈游標排除。
  - `CS-82`、`CS-83` 各拿掉沒大括號本體排除。
  - `CS-81` 拿掉兩層否定。
- 探針 `probe-main` 的 B3 各組用現在的規則重挑,跟 `summary-g4.tsv` 的挑法逐行相同,硬門表 112 這一點站得住。EF 組沒對。

## Findings

severity: major
blocking: 是。照字面實作會漏掉一類該問業務題的條件,型錄文字也跟實際規則不符。
- 段落:〈型錄列一覽〉`CS-81`、型錄 `CS-81` 列、〈實務隱患〉`CS-81` 測試翻不了的條件。
- 問題:文字說排除的是「記錄等級守衛 `logger.IsEnabled(…)`」和「主機環境檢查」,實際規則排除的是任何接收者上叫 `IsEnabled`、`IsDevelopment`、`IsProduction`、`IsStaging`、`IsEnvironment` 的呼叫,連沒有接收者的也排除。功能旗標守衛 `if (flags.IsEnabled("NewCheckout"))` 是典型的業務選擇,測試很容易翻,結果被整個漏掉。
- 實跑:假專案掃描,下列行都沒挑到 `CS-81`:
  - `if (flags.IsEnabled("NewCheckout"))`
  - `if (cfg.IsEnabled())`
  - `if (IsEnabled())`
  - `if (cfg.IsProduction())`
  - 有挑到的是 `if (cfg.IsEnabled)`(屬性)、`if (flags.IsEnabled<Foo>())`(泛型)、`if (cfg.Settings.IsDevelopment)`。同一個名字、寫法一變就進出,規則自己也不一致。
- 佐證:
  - file: `configs/ast-grep/csharp-choice/rules-choice/uoi.yml:64` 的正則是 `(^|\.)(IsEnabled|IsDevelopment|IsProduction|IsStaging|IsEnvironment)$`,沒限定接收者。
  - 樣本只釘 `job.Log.IsEnabled(...)` 與 `env.IsDevelopment()`,所以把正則放寬或收窄都不會紅。
- 建議:限定接收者(`logger`、`_logger`、`Log` 結尾、`IHostEnvironment` 的 `env`),或把型錄與計劃的文字改成實際行為,並放一個旗標守衛的 HIT 樣本。

severity: minor
blocking: 否。文件精度,不改也不會做出壞系統。
- 段落:〈審計修正紀錄〉與上一批計劃決策 d3、d4(取代清單)。
- 問題:d3、d4 只點名上一批 S1 的「69 列」與「全文沒有 `CS-76`」。S1 條款還寫著「規則包 不得 有多出的列號」,現在規則包多了 45 條,字面上直接違反;綁它的測試已改成只看 `CS-48` 到 `CS-75`。這跟前掃漏掉 S5 是同一種漏法。
- 另一處:`CSharp選擇點回指_計劃` 預期值表 S7(第 508 行)還寫「型錄多一列 `CS-99`、規則包多一條 `CS-98`」。這兩個號現在是真列,綁它的 `t_cs_choice_catalog_selfcheck` 已改成 `CS-9999`、`CS-9998`。那份計劃沒有決策指路,取代清單也沒列它。
- 佐證:
  - file: `docs/lumos-toolchain-knowledge/Projects/CSharp型錄與業務選擇點_計劃.md:567`(S1 字面)。
  - file: `docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:508`。

severity: minor
blocking: 否。證據檔的可追溯性,不影響實作。
- 段落:〈為什麼〉(「原型的數字都出自 `prototype-phase1.md`」)與〈審計修正紀錄〉第 6 項(重編成連號)。
- 問題:計劃只在一句括號寫了 `CS-117` 原型時是 `CS-119`,沒有完整的舊號對新號對照表。`prototype-phase1.md` 與 `evidence/steal/pts-*.txt` 全程用原型舊號,對現在的型錄會指錯列。
- 實跑:
  - 該檔寫「### CS-119 GetValueOrDefault()」,現在的 `CS-119` 是 `EntityState.Unchanged`。
  - 該檔寫「### CS-117 MaxBy」,現在 `CS-117` 是 `GetValueOrDefault()`。
  - 該檔另有 `CS-121` 到 `CS-125`,而這幾個號是「列號不重用」之後下一批會發的新號。
- 佐證:file: `governance/review-reports/CSharp選擇點第三批/evidence/prototype-phase1.md:700,712,724`;驗證筆記裡 grep 不到「重編」、「舊號」。
- 建議:在驗證筆記加一張舊號對新號對照表,並註明那兩份卷證是舊號。

severity: minor
blocking: 否。每筆壞法只多一次逾時等待,放行就能過。
- 段落:〈實務隱患〉「迴圈游標的 `+=`、`-=` 不挑」與 `CS-81` 的排除清單。
- 問題:作者替 `CS-82`、`CS-83` 排除游標,理由是換了方向迴圈不會結束、壞法只會跑到逾時,但同一理由的兄弟形狀沒處理。
- 實跑(`CS-81` 照挑):
  - `while (reader.Read())` 換成 `while (!reader.Read())`。
  - `while (e.MoveNext())` 換成 `while (!e.MoveNext())`。
  - `while (q.TryDequeue(out var item))` 換成 `while (!q.TryDequeue(out var item))`。
  - 讀到結尾後 `Read()`、`MoveNext()` 永遠回 false,換成取反版會無限迴圈。這幾種 ADO.NET、列舉器、佇列的寫法在業務碼很常見。
- 實跑(`CS-82` 照挑):`while (true) { offset += size; if (offset >= total) break; }` 的 `offset += size;` 照挑 `CS-82`,換成 `-=` 後 `offset >= total` 永遠不成立,同樣無限迴圈。排除只看 `while`、`do` 的條件,認不得 `while (true)` 加 `break`。
- 以上是看程式與 `choice-points` 掃描輸出推的,我沒用 dotnet 實際跑出逾時。
- 建議:把這幾種列進已知限制,或讓 `CS-81` 讓開 `Read`、`MoveNext`、`TryDequeue` 一族。

severity: minor
blocking: 否。措辭,不影響行為,但盲判代理拿到的材料會缺一段。
- 段落:型錄 `CS-82`、`CS-83` 的「為什麼行為不同」欄。
- 問題:這一欄會被原樣印出來,一處是存活行底下的「為什麼行為不同:…」,另一處是 `choice-layer --template` 的「型錄說明」。
  - `CS-83` 寫「候選寫 `$A + $B` 的理由同 CS-82」,盲判代理只拿到這一列的材料,看不到 `CS-82`,這句等於空的。
  - `CS-82` 寫「候選寫 `$A - $B` 是引擎只換運算子記號的第一個字元」,是實作備註,不是給作者看的業務問題。
- 佐證:file: `scripts/lumos:84812`、`scripts/lumos:87448` 把 `why` 欄原樣印出(`_choice_why_line`);型錄 `CS-82` 在 `skills/csharp-idioms/checks-catalog.md:158`、`CS-83` 在同檔 159 行。
- 建議:把引擎實作細節搬到型錄規則欄,「為什麼」欄只留業務問題與方向。

severity: minor
blocking: 否。治理與時程風險,不影響實作。
- 段落:〈實務隱患〉`REVISIT:2027-01-05`、`REVISIT:2027-02-02`、RETIRE-IF 範圍 1。
- 問題:這三條的判讀資料在各消費專案自己的治理帳,工具鏈 repo 沒有。上一批計劃自己排了「`REVISIT:2027-03-31` 人裁要不要建 C# 消費專案名冊」,日期晚於這兩個早期檢查,所以到期當天沒有名單可走。
- 日期本身會觸發:`doctor` 的 E5 會唸 `REVISIT:` 行。但「沒事件就順延」會讓 `CS-117` 的早期訊號在沒人巡的情況下默默變成八週後再看。
- 對照:上一批 `REVISIT:2027-03-05` 量「已殺掉的行現在改挑新列」,涵蓋 `CS-48` 起,字面上含第三批,但那份只在第二批的脈絡下寫。第三批的 REVISIT 只量「新舊規則包搶行數」,沒量帳上殺掉或放行紀錄被新列蓋住的行數。
- 建議:先把名冊那條提前到 2027-01-05 之前,或在第三批 REVISIT 加一條對帳數字。

## 逐項表態(你這一席的題目)

- **既有處置會不會失效**:不會失效,也不會重做。
  - 行指紋是 `_choice_fp`:檔名加那一行與前後各 2 行的原文,不含列號與壞法。
  - `_choice_disposition` 的判法跟計劃寫的一致:放行就沿用;殺掉且測試仍被條款綁就沿用;存活但 `new_sha` 不同、且不是依覆蓋判的,當沒紀錄;跑不出結果一律重跑。
  - 後果是「新壞法不在已放行或已殺掉的行上跑」。這是引擎既有行為,計劃已誠實寫出。
  - 不屬於我的 finding,但接手的人要知道:舊的放行理由會蓋在新列上,回退時方向相反。
- **一次推送多跑幾個壞法、多久**:合理。
  - 真實專案有壞法的行多 7.2%(1647 變 1766);500 行推送約多 3 個、p95 約 7 個。
  - `_CHOICE_MAX_MUTANTS=30`、`_CHOICE_MAX_SECONDS=1800` 是每趟上限,只是把同樣的工作切成幾趟。
  - 另一個風險:掃描超時時,整批掃描失敗會退回逐檔掃,一支深巢狀大檔吃光剩下時限,排在後面的檔都記成「沒掃到」。計劃寫「那支檔記成沒驗到」,實際會連帶別的檔。
  - 這屬於引擎既有行為,第三批只是讓它更可能發生,沒另列 finding。
- **列文呈現**:`choice-points` 不印列文。存活行底下與 layer template 都會印型錄「為什麼行為不同」欄,所以只有 `CS-82`、`CS-83` 兩列有上面那一條的問題,其餘列夠用。
- **舊號與「69 列」殘留**:
  - README、README.en 與 `skills/csharp-idioms/SKILL.md` 都沒有殘留的「69 列」。
  - 上一批計劃、`CSharp規則包地基…`、`CSharp資安靜態檢查…` 的 69 是歷史記錄,不必改。
  - 只有上面兩條取代清單漏列與原型舊號。
- **決策 d3**:第 1、2 項已指出的缺口之外,d3、d4 本身寫得清楚。
- **〈不做〉的回頭條件**:
  - `++`/`--`、泛型引數、`Forbid` 都有 REVISIT,日期存在,`doctor` 會唸(上述名冊問題另計)。
  - `Contains`、`First` 換 `Last`、`Take + 1`、`ThenBy` 拿掉沒有 REVISIT。這是刻意,寫了「不收」的理由。
- **守檔筆記 `Systems/csharp規則包`**:
  - 與落地一致:樣本確實 8 支、about_code 已加 `choice-batch3.cs`、`verified_by` 已加驗證筆記、WHY 與 PITFALL 的測試名都存在。
  - 型錄「第三批」說明段的數字(114、45、五種沒收)也一致。
  - 不一致只有上面 `IsEnabled` 那條:型錄與計劃寫的排除範圍比規則窄。
- **驗證筆記的 FACT 行**:
  - 數字自洽:112 = 106 + 6、112 = 102 + 10、修補前 114 = 106 + 8 = 102 + 12、搶行 39 = 11 + 28。
  - 前面「探針現況」一節跟我重挑的結果相符。
  - 「API 換 API 0 行」是凍結語料上的數,現在樣本 `choice-batch3.cs` 已有六行 API 換 API,所以這個 0 不能拿來描述現況。計劃正文有講清楚,FACT 行沒帶這個但書,屬文字精度,不另列。
- **r1-preflight 第 ④ 類(機械宣稱驗語意)**:沒有新增 finding。
- **本輪新寫的「會怎樣」**:
  - 規則排除沒有誤傷 `[JsonSourceGenerationOptions]`、事件接線認不出的兩種、`sum += item.Price` 這幾個該挑的。
  - `CS-96` 限定 `Math`、`decimal`、`Decimal` 屬實。
  - `EntityState` 兩列不挑 `case` 標籤屬實。
  - 唯一誤傷是上面 `IsEnabled` 那條。
- **實務隱患逐類**:
  - 併發、資源:無,靜態資料,沒有執行期新碼。
  - 效能:`CS-81` 的深巢狀成本,測試守住了三處改法,殘餘在計劃已寫明。
  - 回滾:〈回退〉可照字面做,沒找到卡點。
  - 守衛面:處置沿用機制屬實,但上面「REVISIT 資料來源」那條是文件預告不足。

最嚴重 severity:major;共 1 條 blocking,5 條 minor 非 blocking。

臨時目錄已用 `rm -rf /tmp/lumos-seat-work/CSharp選擇點第三批/整合-sonnet` 刪除。
