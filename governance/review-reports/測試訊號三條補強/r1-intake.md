preflight-4: ran

# r1 前掃留痕(2026-12-20,一席 sonnet)

四項命中:① 未定義的詞 6 條、② 壞引用 4 條、③ 範圍自相矛盾 5 條、④ 機械宣稱驗語意 12 條(3 條不實、2 條判不準)。①②③ 與存在類直接修真檔;語意類修改前→後:

| 項 | 修改前 | 修改後 |
|---|---|---|
| ④-2 | 經 `_tg_cand` 產候選,自動接上新增告警閘、規格閘綁定測試那一道與 lint-waive | 自動接上新增告警閘與 lint-waive;規格閘那一道還沒做(Projects/綁定測試敷衍寫法檢查_計劃 status todo),做好時一起認得。編排者重現:`grep -n "_tg_fn_findings(" scripts/lumos` 只有 `_tg_fn_cands` 一處呼叫 → HIT |
| ④-3 | 規則 id 收進 `_TG_SINGLE_VERSION_RULES`(紅燈版鏈照它跳過) | 紅燈版鏈呼叫時本來就 `single=False`,常數是第二道過濾、照既有六條同步。重現:`scripts/lumos` 70489–70490 → HIT |
| ④-9 | CsCheck 4.9.1 分類版只印分佈表、不會因某類太少而失敗 | 依據改寫成「簽名沒有門檻參數」,實作時在實驗專案實跑一次確認某類 0 次照樣綠 |
| ③-1 | 門檻 20 次且 1% 取大 | 門檻只看絕對次數 20(原寫法連報告自己 2 萬輪 76 次都判紅) |
| ③-2 | S5 一行 3000 個 `if (a)` | 一行 2000 個 `if(a) `(約 1.2 萬字,不超過 `_TG_MAX_LINE_CHARS` 2 萬字) |
| ③-3 | `fail()` 在條件裡也算條件斷言 | 明確失敗(fail、throw AssertionError)一律算無條件,避免 `if (x != 預期) fail()` 誤報 |

沒有動到核心裁定節,不升級成正式 finding。

## r1 收貨(2026-12-20,四席:正確性、邊界、整合、架構對齊)

機械收貨:四份報告都過 report-normalize;refcheck 全部對得上。邊界、整合兩席第一次交回沒寫「引句：」行,退回原席只補引句(內容、條數、等級不改),第二次全數錨定。正確性席 c6 的引句把原文「」改成『』、架構對齊席 a1 的引句只抽到「抓不到」(不到 10 字),兩條引句錨不到、不採信為席位發現;c6 跟 b4 同一件事、a1 編排者自己讀標準第 39 行重現,都照編排者重現處置。席位沒有動工作目錄,邊界席的臨時目錄已自刪。

編號:c=正確性(10 條)、b=邊界(11 條)、i=整合(9 條)、a=架構對齊(5 條,依報告出現順序:a1 C# 句的位置、a2 實跑開關命名、a3 測試名自成一組、a4 Kotlin 小節結構、a5 C# T5 形狀);架構席問 4 的 ⚠ 沒有等級,併入 i9。

### 重現表(編排者自己查的)

| 發現 | 怎麼查 | 結果 |
|---|---|---|
| c1、b1 | 原型(repo 外)照原〈用詞〉取第一個 should:`if (a) r shouldBe 1 else r shouldBe 2` 判成列 | HIT 重現 |
| c2、b7 | 原型:`else { throw IllegalStateException(…) }`、`?: error(…)` 照原〈用詞〉判成列 | HIT 重現 |
| c3、b2 | 原型照原〈用詞〉逐分支掃描:一行 2000 個 `if(a) ` 規則 0.185 秒(席位自寫版 0.47–0.79 秒);加記憶終點後 0.006 秒 | HIT 重現(本機數字比席位小,但乘積形狀一致) |
| c4、b3、i2 | 讀 `skills/csharp-idioms/test-templates.md` 〈使用前提〉:有「打到真資料庫就把 `Iter` 調小」;算 Iter=50 時「有重送沖正」期望約 18 次 | HIT 重現 |
| c5、b4 前半 | 微軟文件:執行緒池先長到核心數 2–3 倍、之後每秒加 1–2 條;`Barrier` 同步等待佔住執行緒是據此推論,沒有直接文件 | 採信(推論) |
| c6、b4 後半 | 實驗專案(repo 外,net9.0、xUnit 2.9.3):假實作讀寫之間留 `await Task.Delay(1)`,正確版連跑 8 次全綠、拿掉鎖連跑 8 次全紅 | 修法驗過 |
| c7 | 原型:`if (a) {…} else { if (b) {…} }` 不列、`else if` 版列 | HIT 重現 |
| c8、b6 | 讀 `_TG_INFIX_RE`:`shouldSkip` 後接 `)` 會命中;讀 `_tg_statement_spans`:`promise.fail(e)` 起點在 `fail` | HIT 重現 |
| c9、b7 後半 | 讀 `_tg_has_assertion`:`expected =` 算斷言;原〈用詞〉沒算 | HIT 重現 |
| c10 | Kotest 全域設定頁:預設 1000 次 | HIT 重現 |
| b5 | 原型:2100 行條件斷言後接無條件斷言,spans 只回 2000 筆 | HIT 重現 |
| b8 | 對照原〈用詞〉「`if (`」與 S5「`if(a) `」 | HIT 重現 |
| b9 | 讀 `t_csharp_t4_recon_shape` 夾具:`Tolerance = 0m` | HIT 重現 |
| b10 | CsCheck 4.9.1 套件 XML:`seed` 說明是「第一次迭代用的種子」 | 修法方向不成立(見處置) |
| b11 | 讀 `_TG_MAX_LINE_CHARS` 那支:超長行換成空行 | HIT 重現 |
| i1 | 讀 `scripts/test_lumos.py` 的 `_KT_STATS_LINES`:統計數字寫死 | HIT 重現 |
| i3 | 讀 Kotlin 範本檔頭第 3 行「每一格都實跑過」;計劃沒有建驗證紀錄的步驟 | HIT 重現 |
| i4 | 讀紅燈版鏈 `single=False`;`_TG_SINGLE_VERSION_RULES` 在測試總檔沒被引用 | HIT 重現 |
| i5 | 讀 `t_csharp_t4_recon_shape`:改壞案例寫死 `Sample 9` | HIT 重現 |
| i6 | 讀 `06-代碼審與推送.md`:列 `tq/` 候選那一格 | HIT 重現 |
| i7、a5 | 讀 `skills/csharp-idioms/SKILL.md`:只指到 T4 | HIT 重現 |
| i8 | 原範圍第 8 項只寫「各寫一句」 | HIT 重現 |
| i9 | 三支文件檔沒有任何 Systems 節點的 about_code | HIT 重現 |
| a1 | 讀標準「抓不到」:已有「其他語言(例如 .cs)的檔會在提醒裡講沒比過」 | HIT 重現 |
| a2 | grep 測試總檔:只有 `LUMOS_RECON_DOTNET`、`LUMOS_ARCH_DOTNET` 這種主題命名 | HIT 重現 |
| a3 | 讀三支共用 test-guard 測試:有 `_tqn_perf` 等現成輔助 | HIT 重現 |
| a4 | 讀 Kotlin 範本 T4 小節標題:測試/好寫法/壞寫法/紅綠矩陣 | HIT 重現 |

### 判讀與處置(35 條:折 33、放行 2;blocking 14 條,來源是各席總結句:正確性 6、邊界 4、整合 3、架構對齊 1)

依根因分組:
- 斷言起點(c1、b1、c8、b6、c9、b5、b11):中綴起點逐個 should 各算、限定前後字元;前一個字是 `.` 的不算斷言;切到上限、`tq/too-large`、`expected =` 不判。〈用詞〉斷言起點與不判的情形、S1、S2、預期值表。
- 明確失敗(c2、b7):擴大成 `fail(`/`error(`/`TODO(`/`throw`,本體有任何一筆就整支不判。〈用詞〉明確失敗、〈實務隱患〉漏報、天花板 8。
- 效能(c3、b2):寫明做法(正規式找終止字、記憶終點、二分查詢)並附原型實測;S5 改成可判的三個輸入加一個截斷輸入。
- if 寫法(b8):`\bif\s*\(`,S1 加不帶空白的例。
- 覆蓋次數(c4、b3、i2、c10):C# 覆蓋統計用自己的 `CoverIter = 2000`,〈使用前提〉調小 Iter 那句補一句;Kotlin 明寫 `checkAll(2000, …)`;S8、S12 加改壞。
- 容差 0(b9):C02 拿掉「差額剛好等於容差」。
- T5 起跑與競態(c5、c6、b4):只用 `TaskCompletionSource`、N=20、庫存 3、逾時 10 秒、假實作留暫停點;S11 加 Barrier 改壞。
- 型錄統計(i1):範圍第 2 項列出每個要改的數與 `_KT_STATS_LINES`;S7、預期值表。
- 驗證紀錄(i3):新〈範圍〉9;Kotlin 範本檔頭那句指向新紀錄;Kotlin 兩節進紅綠矩陣(跟 a4 同一處)。
- S4 殺傷力(i4):S4 改成直接斷言常數含這條 id。
- T4 形狀測試連帶(i5):補 `Sample 9`→`Sample 11`、錯誤訊息與說明的「八」、〈兩條覆蓋統計〉不放圍欄。
- 文件入口(i6、i7、a5):06 文件補候選;C# SKILL.md 與檔頭第 5 行指到 T5;T5 實跑重用 T4 輔助、csproj 照 T4 圍欄;寫明 C# 範本的 T5 是 C# 自己的編號。
- 回頭條件(i8):test-guard 那一句寫成 `REVISIT:[when-status:Projects/CSharp測試比對_計劃=done]`;原第 1 項「那一道還沒做」也改成回頭條件。
- 家(i9):三支文件沒有家節點,理由寫成 Systems/test-guard 的一行 WHY(〈範圍〉9)。
- 架構對齊(a1、a2、a3、a4):C# 句併進「抓不到」既有那一處;開關改 `LUMOS_CONCURRENCY_DOTNET`;S3、S4、S5 改綁三支共用測試;Kotlin 改成〈好寫法:…〉〈壞寫法:…〉兩節並進紅綠矩陣。
- 放行 c7(minor):`else { if … }` 與 `else if` 判法不一致。理由:方向是少報;要一致得把「外層鏈完整就不往裡看」改成遞迴判每一層,判法變複雜、誤報面變大;寫進天花板 7。
- 放行 b10(minor):固定種子。理由:CsCheck 4.9.1 的 `seed` 只管第一次迭代(套件 XML 原文),固定不了整批;改在失敗訊息印出每類實際次數,`CoverIter = 2000` 下最稀一類期望約 712 次,偶發紅機率可忽略;寫進〈實務隱患〉。

### 先查世界

PRIOR-ART: 屬性測試的迭代次數。Kotest 全域設定頁:預設 1000 次,可用 `PropTestConfig(iterations=…)` 或系統屬性改;覆蓋門檻是絕對次數時,次數要跟門檻一起寫明。採用:範本明寫 2000 次。來源 https://kotest.io/docs/proptest/property-test-global-config.html 、https://kotest.io/docs/proptest/property-test-config.html
PRIOR-ART: 並行測試的同步起跑。微軟〈Debug ThreadPool starvation〉:執行緒池長到核心數 2–3 倍後每秒只加 1–2 條,阻塞等待是常見成因,建議 `await`。採用:起跑閘只用 `await` 一個 `TaskCompletionSource`,不用同步等待的 `Barrier`(Barrier 會卡住是依此推論,本機實測 TCS 版穩定)。來源 https://learn.microsoft.com/dotnet/core/diagnostics/debug-threadpool-starvation
PRIOR-ART: 固定種子讓屬性測試可重現。CsCheck 4.9.1 套件內附 XML:`seed` 是「第一次迭代用的種子」。不採:固定不了整批;改印實際次數。來源 本機 NuGet 快取 `cscheck/4.9.1/lib/net8.0/CsCheck.xml`
PRIOR-ART: 斷言起點與明確失敗的判法(c1、c2、b5–b7、b11):屬於這份計劃自己的判法細節,沒有外部做法可查;照 test-guard 既有切法與原型實測定。
