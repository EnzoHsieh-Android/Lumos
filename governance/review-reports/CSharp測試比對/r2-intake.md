# r2 收貨紀錄(CSharp測試比對)

第二輪只審第一輪折入後的計劃(派工附折入差異 `r2-delta.patch`)。開第二輪、不拆小:編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核(第一輪對 642 行計劃折 60 條算正常量;熔斷提示看的是累計;第二輪折數若沒明顯下降再談拆)。

## 席位收貨(六席全部交回後一次寫入)

審材:`r2-snapshot.md`(sha256 390e694d6e87ff77d2726c54bc0d90857e20c59e1d6c9b51e14b81d5e8516bcd,753 行;LUMOS-SPEC `628b4a0fe388f5e97f15911de015350daee99e02`),另附 `r2-delta.patch`(646 行)。六席全新、全部 sonnet;外家未派,結論是「只有同一家模型審過」。

席位與報告:正確性 16 條(major 4)、邊界 10 條(major 1)、整合 13 條(major 3)、資源併發 9 條(major 2)、回滾 6 條(major 4)、架構對齊 5 條(major 2)。共 59 條,major 16(第一輪 64 條、major 20)。

圖譜鏡頭:派工前一刻暖鏡頭,逐席依序派;六席逐字稿都有「lumos 自動附加」段(各 2 處)。

收貨四道:
- report-normalize:五份第一次就是正規化格式;整合席第一版用粗體標題加 `[major]`、列表式 blocking,轉不了,退回該席只改格式重交,重交版已是正規化格式(編排者沒有動它的報告)。
- quote-check:五份全數錨定;整合席 13 句有 6 句錨不到(#2、#9–#13;該席自述這幾句是憑記憶挑的近似原文)。錨不到的引句不採信,那 6 條改走下面的機械重現,全部重現得出,照撈回。
- refcheck:六份 missing 0。
- seat-check:派工單沒列材料清單,vacuous 豁免(只觀測)。

臨時目錄:六席交齊後編排者 `lsof +D` 確認沒有程序開著,用字面路徑刪掉整個迴圈臨時目錄 `/tmp/lumos-seat-work/CSharp測試比對`。

編號:C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾,A=架構對齊(F 序號);數字照各席報告的條目序號。

### 編排者重現(佐證通道)

| id | 席位宣稱 | 重現 | 結果 |
|---|---|---|---|
| C3 | 常值定義與 S4 的 `CollectionAssert.AreEqual(new[] {1}…)` 列矛盾 | 快照範圍 3 常值定義那句(第 138 行)與預期值表 S4 列(第 516 行)並讀;原型 `LIT` 收 `@?\$?"…"` | HIT |
| C4 | 單條 ast-grep 規則帶不回多個修飾字 | ast-grep 0.51.2,`kind: method_declaration` 加 `has: {kind: modifier, pattern: $MOD}` 對 `public static async void M1()` | HIT:只回 `['public']` |
| C2 | 類別層級 `[TestFixture(Ignore=…)]` 不報 | 快照搜 `TestFixture(` 參數形 0 處;原型 `cskip` 對類別屬性另比 `SKIPARG` | HIT |
| C9 | 資料列名單與原型不一致 | 原型 `DATA` 含 `Values`、`ValueSource`、`Range`,快照寫這三個不列又寫有出入照原型 | HIT |
| B1 | 中文檔名被 git 加引號,增刪行對不到檔 | 臨時 repo 預設設定下 `git diff -U0` 檔頭是 `diff --git "a/\346…"` | HIT |
| I2 | 沒宣告測試平台時單跑 `lumos test-guard` 漏 C# 的沒比過 | 主線 `_unseen_files` 在 `memo["decl"] is None` 時回 None | HIT |
| I3 | 要改的既有測試漏 `t_honest_code_loop_ok_names_unseen` | 主線 test_lumos 該測試斷言「作弊比對 2 支 .cs」;快照搜這個測試名 0 處 | HIT |
| I9 | 依賴清單漏選擇點那批的符號 | 快照〈落地順序〉依賴項沒有 `_ChoiceNoTool`、`_choice_sg_version`、`_CHOICE_SYNTAX_RULE`、`_CHOICE_BATCH_SHARE`、`scan_ext` | HIT |
| I10 | `_TG_WHY` 讀者沒對帳 | 快照搜 `tq_wiring_problems`、`t_tq_catalog_rows_wired` 0 處;refcheck 確認兩者與四支直讀測試存在 | HIT |
| I11 | `code-loop check --json` 夾帶 `lint_new.guard` 沒進合約 | 主線 `code-loop check --json` 印整個 verdict(refcheck ok);快照 `--json` 合約只談 `lumos test-guard` | HIT |
| I12 | 同步清單漏 `lint-new --diff` | 快照搜 `lint-new --diff` 0 處;主線 `lint-new --diff` 跑同一個 verdict(refcheck ok) | HIT |
| I13 | 技能文件 `03-寫回圖譜.md` 那句過時 | 快照搜 `03-寫回圖譜` 0 處;該檔那句仍寫 `tq/not-run` 只對 JUnit(refcheck ok) | HIT |
| R1 | 新舊同掃時 `new/` 排在 `old/` 前,逾時丟的是舊版 | 選擇點那批 `cdd0f361d:scripts/lumos` 的 `_choice_scan`:`enumerate(sorted(texts.items()))` | HIT |
| R4 | 預篩長正則比固定字串慢,第二輪起樣式長度有天花板 | 本機 `git grep -h` 列出 `-f <file>  read patterns from file`;速度數字是席位實測,編排者沒重跑 | HIT(可從檔讀樣式;倍率採信席位) |
| RB3 | `guard-run` 進版控帳違反分流政策 | 主線 `_GOV_LOCAL_PAIRS` 上方註解:檢查自動跑的例行觀察進本機帳,例行推送後版控檔一個位元組都不動 | HIT |
| RB4 | 回退沒把 `_lint_new_guard` 改回呼叫 `_tg_analyze` | 快照搜 `_lint_new_guard` 改呼叫的地方在範圍 9、〈要改的既有測試〉與〈回退〉第 4 步;回退各步都沒有把呼叫改回 | HIT |
| RB5 | 回退時放行檔靠 `rule`/`file` 欄篩會漏 | 主線 `_tg_cand` 的 `key` 是 `sha256(rule, file, ident, nth)` 前 16 碼,從指紋讀不回路徑 | HIT |

其餘條目是讀計劃本文或席位附的 file:line 就能確認的缺漏與矛盾;編排者逐條讀過快照原句。C1 的改名情境、B2 的逐字字串抹掉情境、B8 的方法泛型多載、R9 的呼叫串平方輸出是席位實測,編排者沒重跑;失敗方向已寫明。

### 判讀

- 觀察與判準分開:
  - 事件與量測(I1、R2、RB1、RB2、RB3、R3、C14、I6、RB6):五席從不同方向打到同一處,觀察都成立。判準不採席位各自的補欄位:問題的根是「修掉」這個量法要追同分支後續推送,事件一定缺東西。改用業界現成量法(下方〈先查世界〉):**放行率** = 有放行紀錄的指紋數 ÷ 被擋下過的不重複指紋數,只算模式是擋的專案;不再量「修掉」,也就不需要同分支。事件分兩種:擋下才記版控治理帳(是擋人的決定,跟既有擋下事件同帳);只有提醒或沒檢查到時記本機帳(例行觀察,照分流政策)。事件帶 `mode`、`ref`、候選的 `rule`+`fp`+路徑(走 `_gate_event_fit`)、各子類筆數;off 模式不記。單一規則超過門檻只退那一類,四條都超過才整段撤回。
  - 單一判法(A1、C10、B4):觀察成立。判準:確認自訂屬性時,基底名去 `Attribute` 尾後交給 `_cs_test_attr_pattern(extra)` 判,不另寫「Fact/Theory 結尾」;拿掉「類別名要以 `Attribute` 結尾」(基底條件已經排除 `CoreTest<X>`);下一輪找衍生宣告用找到的類別名原樣(帶不帶尾都照寫的)。
  - 沒檢查到由誰印(A2、I2、I4、B5、B7、C15、I7):觀察成立。判準:C# 的沒檢查到只有一個出口——推送路徑由新增告警閘那段印,誠實層那格對 `.cs` 一律不印;單跑 `lumos test-guard` 由它自己的結果印,不經 `_unseen_files`、不看有沒有宣告測試平台。起點是空樹時 C# 結果帶 `no_baseline`,由同一出口印一行、進 `--json`、補條款。殘留的「比過的 `.cs` 清單」刪掉。
  - diff 取法(B1、R5):照席位:沿用 `_ns_diff`(釘住 quotepath、前綴、hunk 參數),pathspec 只放判成測試檔的路徑(字面 pathspec),有增刪行卻取不到路徑時整個 C# 段記沒檢查到。
  - C1:照原型,用方法本體正規化後的簽名配改名,配上的當既有、拿舊版比。
  - C3:照原型的常值定義(含 `$"…"`,準度數字是用它量的),另加「元素全是常值的集合建立」;S4 那列成立。
  - C4:照席位:方法、屬性、修飾字各一條規則,用位置歸屬(只收本體開始前、最內層方法;參數上的屬性、本地函式不歸)。
  - C6:經典斷言第三個引數只有是字串常值或內插字串時才當訊息,其他當一般引數。
  - C9:資料列名單照原型那十個,刪掉「不確定的不列」。
  - R1:兩版都有結果才分析,任一邊沒結果整檔記沒檢查到;鍵改成新舊交錯。
  - R4:預篩改 `git grep -F -f <樣式檔>`,樣式長度天花板跟著消失,名字數上限照留。
  - R9:`tg-call` 只收敘述層的呼叫,鏈內子呼叫不另收,輸出對鏈長變線性。
  - RB5:擋下訊息印的放行指令一律帶 `--rule`、`--file`;回退清理在各消費專案各自一個提交,缺欄位的條目列出來人看。
  - I10 與架構對齊 ⚠ 的 `_TG_WHY` 鍵形狀:另開 `_TG_WHY_CS`(規則 → 說明),C# 候選先查它、查不到退回 `_TG_WHY`;既有讀者照舊、`tq_wiring_problems` 一併查新表。
- 重複報的同一件:I1≈R2≈RB1(事件缺欄位);RB1≈RB2(量法量不到);R3≈I6(事件長度與筆數);A2≈I2≈B5≈I7(沒檢查到的出口);A1≈C10≈B4(自訂屬性判法);B1≈R5(diff 取法)。

### 先查世界

連兩輪都出現、而且這輪有 major 的組有三組:事件與量測(第一輪 I5、RB1)、沒檢查到的出口(第一輪 I1)、測試屬性名的單一判法(第一輪 O1)。這三組多寫方向行。

- 組一(事件與量測;I1、R2、RB1、RB2、RB3、R3、C14、I6、RB6):
  PRIOR-ART: Google Tricorder 在介面放「沒用」按鈕、持續監看「沒用」點擊率,把它當誤報率,目標約一成以下(Sadowski 等,ICSE 2015,https://www.cs.umd.edu/class/spring2019/cmsc414/papers/tricorder-building-a-program-analysis-ecosystem.pdf);〈Lessons from Building Static Analysis Tools at Google〉把「開發者看了沒採取正面行動」定義成有效誤報(CACM 2018,https://cacm.acm.org/magazines/2018/4/226371-lessons-from-building-static-analysis-tools-at-google/pdf)。採用:用明示的負面回饋(放行)除以顯示次數,不追蹤「後來修掉沒有」。不採:Tricorder 的一成門檻(我們的門檻照計劃原值,量法換、門檻不在這輪動)。
  方向:要換 — 量法從「修掉對放行」換成「放行率」,事件因此不需要同分支追蹤;已代裁(見下),待使用者複核。
- 組二(沒檢查到的出口;A2、I2、I4、B5、B7、C15、I7):
  PRIOR-ART: SARIF 把「工具執行時的狀況」(沒分析到、門檻到了)放在 `invocation.toolExecutionNotifications` 一處,與結果分開(https://llaville.github.io/sarif-php-sdk/2.1/reference/notification);讀報告的一方以那一處判結果完不完整(SARIF 規格附錄 I,轉引自 https://gitlab.com/gitlab-org/security-products/analyzers/report/-/merge_requests/52)。採用:沒檢查到由產生它的那一段單一輸出。
  方向:對 — 第一輪已定由新增告警閘印,這輪補的是「誠實層那格不再印」與單跑出口,不換形狀。
- 組三(屬性名單一判法;A1、C10、B4):
  PRIOR-ART: C# 規格〈Attributes〉屬性用法可省略 `Attribute` 尾、宣告端類別名尾巴只是慣例(https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/language-specification/attributes);Roslyn `QuickAttributeChecker` 只在一處判名字(原樣與加尾各比一次,https://source.dot.net/Microsoft.CodeAnalysis.CSharp/Symbols/Source/QuickAttributeChecker.cs.html)。採用:名字判斷全交 `_cs_test_attr_pattern(extra)`。
  方向:對 — 沿用第一輪定的單一函式,這輪是把漏網的第二份判法收回去。
- 組四(diff 取法;B1、R5):repo 內查證(`_ns_diff`、`_kt_sit_hunks` 遇缺路徑就丟例外),沒有對外查。
- 組五(判讀規則;C1–C9、C11–C13、C16、B2、B3、B6、B8–B10):原型 `cs_tg_v3b.py.txt` 的 `LIT`、`DATA`、`cskip`、跳過呼叫排除、`ExpectedResult`;NUnit `TestFixtureAttribute` 的 `Ignore`、`Explicit` 屬性(https://docs.nunit.org/api/NUnit.Framework.TestFixtureAttribute.html)。
- 組六(資源;R1、R4–R9):`git grep -f` 從檔讀樣式(本機 `git grep -h`);其餘 repo 內查證。
- 組七(回退、文件與同步;RB4、RB5、I3、I5、I8–I13、A3–A5):repo 內查證。

### 處置

59 條全折,不放行、不駁回。

### 代決(工具內部取捨,編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核)

1. RETIRE-IF 與到期重看的量法換成放行率(有放行紀錄的指紋 ÷ 被擋下過的不重複指紋,只算擋模式的專案),不再量「修掉」;門檻值不動。
2. 彙總事件分兩種:有擋下時記版控治理帳,只有提醒或沒檢查到時記本機帳(新種類加進 `_GOV_LOCAL_PAIRS`);off 模式不記;事件帶 `mode`、`ref`、候選路徑與各子類筆數,走 `_gate_event_fit`,截斷的事件以筆數計入、不去重,寫進限制。
3. 單一規則超過門檻只退那一類,四條都超過才整段撤回;回退時 RETIRE-IF 那行標作廢。
4. 自訂屬性:拿掉類別名要帶 `Attribute` 尾的條件;基底名判斷交 `_cs_test_attr_pattern(extra)`。
5. C# 沒檢查到只由新增告警閘那段(推送路徑)與 `lumos test-guard` 自己的結果(單跑)印,誠實層那格對 `.cs` 不印;不看有沒有宣告測試平台。
6. 常值定義照原型(含內插字串),加元素全是常值的集合建立。
7. 資料列名單照原型十個。
8. `_TG_WHY_CS` 另開一張表,不把 `_TG_WHY` 的鍵改成元組。
9. 預篩改固定字串、樣式從檔讀。
10. `tg-call` 只收敘述層呼叫。
11. 彙總事件的說明寫進 `Systems/test-guard`(它的負責範圍含關閘留帳),不寫進 `Systems/pitfalls-code-loop`。
12. 架構對齊席交編排者的另兩件:共用 `tq/` 代號跨語言意思不同、兩種「是不是測試檔」判法,維持第一輪已寫的理由不改;`lumos-choice-` 殘骸照第一輪放行 A5 的理由,不在這份範圍。

### 折入後核對(改稿代理交回後)

- 八組都折進計劃,只改了計劃一支檔(808 行),frontmatter 沒動。改稿代理自查:lint 0;spec-gate rc0(條款 51 條,新增 S50、S51;預期值表 131 列變 149 列);refcheck missing 2(`configs/ast-grep/csharp-choice/`、`configs/ast-grep/csharp-test-guard/sgconfig.yml`,改稿前就有,已知);prose-lint 乾淨。編排者抽查全文:「修掉」「至多 3 筆」「比過的 `.cs` 清單」、兩個舊測試名只剩在修正紀錄與條款對照的改前說明;「同分支」、樣式長度天花板(60000)、「類別名以 `Attribute` 結尾」的收法已無殘留。
- 改稿代理照程式核對後改寫、編排者讀過採用的幾處:
  - 整段撤回的門檻:規格寫「四條擋規則都超過」,但四條裡的 `tq/unparsable` 已定成另算、不併進撤回判斷,改成 `tq/expected-changed`、`tq/skip-added`、`tq/not-run` 三條都超過才整段撤回。編排者採用(規格本身自相矛盾,這是唯一一致的讀法)。
  - `_gate_event_fit` 截斷時只留 `<鍵>_truncated` 旗標、不記丟了幾筆;截斷數改由各規則筆數(不被截)減清單長度算。
  - 事件兩種的名字:擋下 `guard-blocked`(版控帳)、只有提醒或沒檢查到 `guard-run`(本機帳 `docs/.governance-local.jsonl`,`(lint-new, guard-run)` 加進 `_GOV_LOCAL_PAIRS`)。
  - 依賴清單:`_ChoiceNoTool`、`_ChoiceUnverifiable`、`_choice_sg_version`、`_CHOICE_BATCH_SHARE`、`_CHOICE_SYNTAX_RULE` 主線已有;只有帶語言參數的 `_choice_scan`、`_choice_lang_exts`、`scan_ext` 是選擇點那批才有,〈落地順序〉分兩行列。
  - 新增 `tg-constraint` 規則:`tg-call` 只收敘述層呼叫之後,`Assert.That` 引數裡的約束式收不到,另加這條收 `Assert.That`、`Assume.That` 引數裡的呼叫。這是改稿代理加的設計,下一輪席位會看到。
  - `_lint_new_off` 本來就不放 `out["guard"]`,不用改、不用退。
  - `tq_wiring_problems` 在 `configs/ast-grep/kotlin-android/check.py`,不在 `scripts/lumos`。
  - `_lint_waive_cmd` 本來就帶 `--rule`、`--file`,計劃只寫明 C# 照用。
  - RETIRE-IF 拿掉原本「七類提醒沒促成改回」那半句,提醒類改走各自的 REVISIT。
  - `code-loop check --json` 帶的兩份清單不另設上限,跟既有 `cands` 一致。
- 沒做到的:C6(經典斷言第三個引數)沒有另加預期值列,條文已改。
- 改稿代理跑兩次 spec-gate,工具往 `docs/.canary-log.jsonl`、`docs/.governance-log.jsonl` 各追加 2 行留痕,照工具行為留著。
