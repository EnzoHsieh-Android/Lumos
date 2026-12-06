# r2 收貨紀錄(CSharp測試守衛)

## 席位收貨(六席全部交回後一次寫入)

審材:`r2-snapshot.md`(sha256 5e86ac36da2247112664fe07abd243a82ca0e53a89b85516fc192a869d0ce53a,646 行);修訂輪另附 `r2-delta.patch`(第一輪折入的計劃差異,659 行)。

席位與報告(全部 sonnet;外家未派,結論是「只有同一家模型審過」):正確性 17 條(major 5)、邊界 13 條(major 7)、整合 14 條(major 4)、資源併發 10 條(major 3)、回滾 13 條(1–5、6a、6b、6c、7–11;major 9)、架構對齊 8 條(F1–F8;major 1,另 ⚠ 3 條交編排者)。共 75 條,major 29。

圖譜鏡頭:r2 鏡頭算一次約 28 秒、沒有快取命中,掛鉤逾時 45 秒,所以逐席依序派;六席逐字稿都有「lumos 自動附加」段(各 2 處),鏡頭都附上了。

收貨四道:
- report-normalize:四份已是正規化格式。回滾席最後一行「severity: major,共 11 條…」由 `report-normalize --write` 純格式搬成獨立一行(該行是總結句,不是 finding;實際 finding 13 條,記帳照 13 填)。整合席第一版把嚴重度寫在編號同一行、第 3 條起引句沒包「」,工具轉不了,退回該席重排(內容不改);存的是重排版。
- quote-check:邊界、資源併發、回滾、架構對齊全數錨定。正確性席 17 句有 1 句(#5,第 5 條)因引句內含「改到」巢狀引號被截成短句;原句逐字在凍結快照(grep 計數 1),該條由編排者機械重現後採信。整合席 15 句有 2 句錨不到:#1 是前言裡的格式說明、不是 finding;#15(第 14 條)引的是程式 `cmd_bound_tests` 寫死的那句,不在計劃裡——refcheck 對得上那行程式,計劃第 184 行一帶只寫「說明點名結果檔」、沒列改那句外層,機械重現成立,採信。
- refcheck:五份 missing 0;架構對齊席 missing 2,是 `configs/ast-grep/csharp-test-guard/`(計劃要新建)與 `configs/ast-grep/csharp-choice/`(選擇點那批,還沒進主線),已知。
- seat-check:派工單沒列材料清單,六份都是 vacuous 豁免(只觀測)。

編號:C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾,A=架構對齊(A1–A8 對應報告 F1–F8);數字是該席報告裡的序號。本輪沒有指定題。

### 編排者重現(佐證通道)

| id | 席位宣稱 | 重現命令 | 結果 |
|---|---|---|---|
| B1 | `git grep -E` 不認 `\b`、`\s`,rc=1 沒有錯誤訊息 | 臨時 repo 放含 `[Fact]` 的 `a.cs`,`git grep -l -E '\bFact\b' HEAD -- '*.cs'`、`'\sFact'`(git 2.39.2 Apple Git-143) | HIT:兩者都 rc=1、無輸出;`'\[Fact'` 命中 |
| B2、I6 | 沒帶 `-z` 時非 ASCII 檔名被跳脫成引號八進位 | 同一 repo 加 `測試a.cs`,比較有無 `-z` | HIT:無 `-z` 印 `HEAD:"\346\270\254\350\251\246a.cs"`;有 `-z` 印 `HEAD:測試a.cs` |
| B3 | UTF-16 的 `.cs` 粗篩不中 | `iconv -t UTF-16` 造含 `[Fact]` 的 `u16.cs`,同一條 grep | HIT:`u16.cs` 不在輸出 |
| C1、I4、A2 | `_choice_scan_parse` 只認選擇點前綴,其餘規則代號判表壞;只讀 `metaVariables.single` | `git -C l2b show cdd0f361d:scripts/lumos` 讀該函式 | HIT:`startswith(row["arid_prefix"])`/`row["row_prefix"]`,否則 `raise _ChoiceTableBroken`;只取 `.get("single")` |
| R2 | `_choice_scan_each` 每支拿整個剩餘時間、失敗原因是自由字串 | 讀同檔 `_choice_scan_each` | HIT:`left = deadline - time.monotonic()` 直接傳給 `_choice_scan_one`;`bad[rel] = str(e)` |
| R3 | 回傳碼非 0/1 先 raise,輸出超限檢查在後 | 讀同檔 `_choice_scan_one` | HIT:`if rc not in (0, 1): raise _ChoiceUnverifiable`,其後才比 `_LINT_SARIF_MAX_BYTES` |
| C2、I2、R1 | `_tg_analyze`/`_tg_test_rules` 過了截止時間就丟 `TimeoutError` | `grep -n "raise TimeoutError" scripts/lumos` | HIT:四處「比對工具超過截止時間」 |
| RB6a、I11 | 新增告警閘的事件只傳 `(kind, note)`、note 截 120 字 | `grep -n "_gate_event_or_warn(.*_note" scripts/lumos` | HIT:`_gate_event_or_warn(repo_root, _LINT_NEW_GATE_NAME, _kind, str(_note)[:120], hard=False)` |
| C16、I8 | `_run_bound_tests` 只有兩個呼叫端,`guard kill` 不經它 | `grep -n "_run_bound_tests(" scripts/lumos` | HIT:只有規格閘判斷與 `cmd_bound_tests` 兩處 |
| I10 | `_choice_trx_read` 依賴 `_secev_tq()` 配套 | 讀 l2b `_choice_trx_read` | HIT:`depth = getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)`,拿不到就回空 |
| A7、B13 | 選擇點那批已有 `_choice_decode`、`_choice_binary_changed`、`_ChoiceCsRun`、`_choice_trx_limit_note`、`_choice_pack_cfg` | grep l2b `scripts/lumos` | HIT:五個都在 |
| R6 | 既有輸出有上限常數 | `grep -n "^_LINT_NEW_TQ_SHOW\|^_UNSEEN_LIST_MAX\|^_UNSEEN_BUDGET" scripts/lumos` | HIT:50、20、20.0 秒 |
| C5 | 引句被巢狀「」截斷 | `grep -c '的判法:差異的增刪行落在剖得出那一版裡某支測試方法的本體範圍內——新增行對新版的方法範圍、刪除行對舊版的方法範圍' r2-snapshot.md` | HIT:1 |
| I14 | 綁定測試沒證據的外層句子寫死在程式 | refcheck `scripts/lumos:79102` | HIT:「這一支跑完回成功,但它自己的輸出裡看不到有跑過任何測試」 |

其餘條目(C3、C4、C6–C15、C17、B4–B12、I1、I3、I5、I7、I9、I12、I13、R4、R5、R7–R10、RB1–RB5、RB6b、RB6c、RB7–RB11、A1、A3–A6、A8)都是讀計劃本文、或讀席位附的 file:line 就能確認的文件問題或缺漏,編排者逐條讀過,全部成立,不另列命令。R3 的 rc=-25(SIGXFSZ)與 B10 的 83MB/337MB 量測是席位在臨時目錄實測,編排者沒重跑;結論(超限可能先以訊號結束、計劃的例子沒超過 64MiB)由上面 R3 的程式順序與計劃自己的 52,490,624 位元組數字即可確認。

### 判讀

- 觀察與判準分開:
  - A1(誠實層自己跑比對引擎)的觀察成立;判準「照鄰居,沒有閘結果就不算」採用,並一併解掉 I3(路徑判 vs 內容判):誠實層對 `.cs` 只扣「這次比對回報比過的檔」,不自己判測試檔,沒有閘結果時 `.cs` 照舊唸沒比過。
  - RB6b 的觀察(比例沒有最小樣本)成立;判準「N 個專案出現就退」不照抄,改成最小樣本加零分母規則,數字是設計者定、到期重看以實際資料重定。
  - RB10 的觀察成立;單一專案的出口其實已有既有旁路(`bound-tests --skip --note` 留痕),計劃沒點名;折法是點名它,再補這一半自己的退場條件。
  - B3/R3 的判準「UTF-16 進 `cs_unreadable`」「訊號結束歸資源超限」採用。
  - B10/R4 的觀察成立(例子沒超過上限);判準改成「預期值表用把上限常數調小的夾具觸發」,不靠巨大輸入。
- 架構對齊 ⚠ 三條:
  - A3(原因代碼底線 vs kebab):同一份計劃另一組事件值是 kebab,Kotlin 對應 id 也是 kebab;改成 kebab(`cs-unreadable` 等)。
  - A4(同一個 `tq/` id 跨語言異義):保留共用 id,以 `(語言, 規則)` 查說明;在〈用詞與出處〉寫明這是刻意,輸出一律印該語言版說明。理由:另取 id 會讓既有放行、文件與統計要分兩套。
  - A6(規則包自檢):`check.py --choice-pack` 綁型錄,測試守衛沒有型錄,改用專用測試;規則包目錄照鄰居放 `sgconfig.yml`(`ruleDirs`)、樣本行尾標記照鄰居格式。
- 重複報的同一件:C1=I4=A2(掃描器共用不完整);C2=I2=R1(掃描吃光截止時間);C16=I8(讀者指名錯);B2=I6(`-z`);B10=R4(例子沒超過上限);RB8=I12(`guard kill` 退化沒有回頭條件);RB6a=I11(擋下事件帶不出規則與指紋);RB3=I9(`TEST_METHOD_RE` 擴充要獨立提交);A1=I5 前半(S26 情境);A7=B13(`_choice_decode` 沒點名);C3=B9 一部分(`#if` 新舊與巢狀);C8=I9 一部分(共用清單)。各席各記一條,折法相同。

### 先查世界

這是第二輪。下面每組都在第一輪出現過、這一輪又有 major,所以每組加一行方向。

- 組一(掃描器共用與失敗原因分類;C1、I4、A2、A7、R3、B13、I10):PRIOR-ART: SARIF 2.1.0 把「工具沒能處理某檔」放在 `toolExecutionNotifications`,每筆帶 `descriptor.id` 這種機器可讀代號,不靠解析文字(https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html);Semgrep 的跳過檔以清單輸出,原因分「超過大小」「逾時」等類(https://semgrep.dev/docs/kb/semgrep-code/semgrep-scan-troubleshooting)→ 採用:掃描器逐檔失敗改回結構化原因(種類+文字),判讀依種類分流,不解析中文字串;共用時把綁死選擇點的三處(剖析的規則代號分桶、規則包設定、暫存前綴)改成參數。
  方向:對 — 第一輪定的「共用選擇點掃描器、不另寫」方向不變,缺的是點名要改的函式與介面;上面兩個來源都是結構化原因代碼,與此一致。
- 組二(時限與資源;C2、I2、R1、R2、R9、R10、R5、B10、R4):PRIOR-ART: Semgrep `--timeout` 是「單一規則對單一檔」的秒數上限、`--timeout-threshold` 是同檔逾時幾次就放棄、`--max-target-bytes` 是單檔大小上限,超過的檔跳過並列出(https://semgrep.dev/docs/kb/rules/rule-file-perf-principles 、https://semgrep.dev/docs/getting-started/cli)→ 採用:C# 掃描另設自己的截止(只占總時限的一部分,其餘留給後處理)、每支檔另設單檔秒數上限;掃不完的檔照實列出、不擋;後處理本身逾時照 Kotlin 既有行為(記成沒跑完)。
  方向:對 — 單檔上限加跳過清單是 Semgrep 的既有形狀;第一輪只補了「整批占一半」,缺單檔上限與尾端預留,這輪補齊即可,不換形狀。
- 組三(粗篩;B1、B2、I6、B3、B4、B11):PRIOR-ART: git grep 官方文件:`-E` 是 POSIX 延伸正則、`-P` 要編進 libpcre 才有、字邊界要用 `-w`;`-z` 讓檔名照原樣輸出(https://git-scm.com/docs/git-grep);`core.quotePath` 預設會把非 ASCII 檔名跳脫(https://git-scm.com/docs/git-config)。git cat-file `--batch` 一次取多個物件的原始位元組(https://git-scm.com/docs/git-cat-file)→ 採用:改動清單裡的 `.cs` 已經由 `_tg_changes` 給出原字檔名,不再用 `git grep` 篩「改動清單裡的檔」;直接用 `cat-file --batch` 取兩版位元組(受 `_TG_MAX_BYTES`、`_TG_MAX_TOTAL` 限),先判 BOM/NUL 再用 Python 正則判有無測試屬性。只有「找自訂屬性宣告檔」要掃整棵樹,這一步保留 `git grep`,固定 `-z`、只用 POSIX 字元類,rc≥2 當比對出錯,並加自檢。
  方向:要換 — 第一輪採的 `git grep` 篩改動檔,這輪連三個寫法(方言、檔名跳脫、UTF-16)被打穿;改成對已知檔名直接取位元組、用同一個 Python 正則判,讓方言與跳脫整類不存在。依據上面 git 文件三則(方言、`-z`/quotePath、cat-file)。屬工具內部取捨,編排者依授權代裁,列入下面代決清單。
- 組四(剖不出與「改到」判定;C5、B7、B8、B5、B6):PRIOR-ART: git diff 文件:二進位或 `-diff` 屬性時只報「檔案不同」、沒有逐行差異;改名偵測 R100 表示內容相同(https://git-scm.com/docs/git-diff 、https://git-scm.com/docs/gitattributes)→ 採用:「改到」改用單一規則:有內容變動、而且任何增刪行落在剖不出的那一版、或落在剖得出那一版的測試方法內,就算改到;內容相同(純改名、只改權限)不算;新增檔或刪除檔以存在的那一版判。
  方向:對 — 延續第一輪「判不出就當成改到」的保守方向(四之一甲),這輪補齊單版檔與純改名兩個邊角;git 文件對 R100 與二進位的定義支持這個切法。
- 組五(判讀規則定義;C3、C4、C6、C7、C8、C10–C13、C17、B9、B12):PRIOR-ART: NUnit `[Ignore]` 可放在類別上整個測試類別略過、NUnit 3 必須給理由(https://docs.nunit.org/articles/nunit/writing-tests/attributes/ignore.html);MSTest `IgnoreAttribute` 可用於測試類別或測試方法、不繼承(https://learn.microsoft.com/en-us/dotnet/api/microsoft.visualstudio.testtools.unittesting.ignoreattribute);第一輪已引的 MSTEST0030 與兩家斷言簽名 → 採用:類別層級的 `[Ignore]`/`[Explicit]` 這次加上算 `tq/skip-added`;其餘照第三版原型的定義補齊(哪些理由只判這次才出現、`public` 只對 MSTest 判、斷言的定義與弱化的三種量法、具名引數與泛型頭)。
  方向:對 — 判讀一律以已量過的第三版原型為準,這輪的 major 都是計劃把原型寫窄或漏寫,不是原型方向錯;依據是卷證 `evidence/w35` 的原型與上面兩則官方屬性頁。
- 組六(資料通道與量測;I1、I11、RB6a、RB6b、RB6c、RB7、R6、A5、I5 後半):PRIOR-ART: 本 repo 的 `_gate_event` 已有 `extra=` 參數可帶結構欄位,`_bound_tests_log` 已有 `secs`、`calc_secs` 這類可選欄位;SARIF 的 `result.fingerprints` 用指紋去重同一個結果(同上 SARIF 規格)→ 採用:擋下事件走 `_gate_event` 的 `extra` 帶規則、指紋與推送起訖;`_bound_tests_log` 加可選 `extra`(預設 None)帶各原因的計數;所有比例按指紋去重;每個到期重看要數的分項都在 `--json` 或事件裡有欄位。
  方向:對 — 第一輪定的「量測靠治理帳」方向不變,缺的是欄位定義;沿用既有 `extra` 與指紋去重,不另建資料管道。
- 組七(回退與退場;RB1–RB5、RB8–RB11、I9、I12、I7):PRIOR-ART: Pete Hodgson〈Feature Toggles〉依壽命分類開關(https://martinfowler.com/articles/feature-toggles.html);Thoughtworks 建議開關附到期日、退場時連測試一起清(https://www.thoughtworks.com/en-au/insights/blog/continuous-delivery/managing-feature-toggles-teams)→ 採用:兩半各自一張對等的退場清單(程式、測試、KEY 行、決策翻回、提醒、REVISIT 以 `[closed:日期 理由]` 作廢);`TEST_METHOD_RE` 擴充獨立成先落地的共用提交;單類升降級照實寫成「改表、改條款與測試、改標準文件與 `_TG_LIMITS`、簽名」。
  方向:對 — 第一輪定的「兩半分開落地、各自可退」方向不變,這輪補的是清單對等與共用提交;兩個來源都要求退場連測試與設定一起清。

### 處置

- 折入(75 條):C1–C17、B1–B13、I1–I14、R1–R10、RB1–RB5、RB6a、RB6b、RB6c、RB7–RB11、A1–A8。折入規格:`r2-fold-spec.md`(同目錄)。
- 放行:無。
- 重現不到而沒折沒放行:無(refuted-set none)。
- finding-kind:全部 spec(被審文件缺陷)。
- 第一輪改稿代理留給本輪判的兩點:①「逾時只報不擋、部分偏離『比對出錯不放行』」——本輪 C2、I2、R1 判成「照字面做不出來」而非方向錯;折法把偏離收窄到「C# 掃描階段的單檔逾時與資源超限」,後處理逾時照 Kotlin 記成沒跑完;落地時在 `Systems/test-guard` 用 `lumos decision-add` 記這筆部分偏離。②「擋下事件由誰寫沒指定」——即 RB6a、I11,照組六折。

### 列給對方會談(代決的工具內部取捨,待使用者複核)

以下都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核:

1. 篩改動裡的 C# 測試檔不再用 `git grep`,改成直接取兩版位元組、用 Python 正則判;`git grep` 只留給找自訂屬性宣告檔(固定 `-z`、POSIX 字元類、rc≥2 當出錯)。
2. C# 掃描另設截止:只占比對剩餘時間的六成,其餘留給後處理;每支檔另設單檔上限 30 秒。六成與 30 秒是設計者定、沒有量測依據,到期重看以實際逾時資料重定。
3. 「改到」的單一規則:有內容變動,且任一增刪行落在剖不出的那一版或剖得出那一版的測試方法內;純改名與只改權限不算;新增的剖不出檔擋;刪除的剖不出檔只走整檔刪除的提醒、不另出 `tq/unparsable`。
4. 誠實層對 `.cs` 只扣「這次比對回報比過的檔」,不自己跑比對、不自己判測試檔;沒有閘結果時 `.cs` 照舊唸沒比過。
5. 原因代碼改 kebab:`cs-unreadable`、`cs-parse-error`、`cs-scan-timeout`、`cs-too-large`(整檔太大或有行被抹掉)、`cs-no-tool`(沒裝 ast-grep);全部只報不擋。
6. `_tg_analyze` 保留原本兩元組回傳,新增 `_tg_analyze_full` 回完整四樣,免得改既有約 79 處測試。
7. 新測試一出生就包在 `#if` 裡、條件不只目標框架或平台符號時,跟「這次才被包住」同樣擋;`#if false` 算無條件不執行(擋),`#if true` 等於沒包。
8. RETIRE-IF 的最小樣本:去重後擋下至少 20 筆、來自至少 2 個專案才判;不足就延到下一個到期日,不撤。
9. 規則包自檢用專用測試,不掛 `check.py --choice-pack`;規則代號一律 `tg-` 開頭。

### 折入後核對(改稿代理交回後)

- 改稿規格組七把「決定跳不跳過濾冒煙」「記 `unfilterable`」寫成 `cmd_bound_tests`,錯;程式裡做這兩件事、也印那句寫死說明的是 `_bound_tests_check`(`cmd_bound_tests` 與 code-loop check 都經過它)。改稿代理照程式寫成 `_bound_tests_check`,編排者 grep 核對同意。
- C12 的例子(`Assert.Equal` 改 `Assert.True(true)`)會被補上的「相等比對數變少」量法抓到,改稿代理把抓不到清單改成「句數與相等比對數都沒少的永真斷言替換」,同意。
- 偏離範圍:沒裝 ast-grep 歸 `cs-no-tool` 只報不擋也是偏離「比對出錯不放行」,改稿代理一併寫進〈舊否決比對〉那列與〈要人裁〉二十三,同意(是代決五的延伸,待使用者複核)。
- 正式碼 `.cs` 占讀取額度的代價因組三改形狀而回來;計劃只寫成超限照實列 `cs-too-large` 並在〈實務隱患〉記一行,沒有解法——留給下一輪席位判。
- 綁定測試那半的到期重看綁 `when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence`(那一半沒有新檔可綁),擋下事件種類名定為 `blocked-cs-candidate`,同意。
