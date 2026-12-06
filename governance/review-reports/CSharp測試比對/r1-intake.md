# r1 收貨紀錄(CSharp測試比對)

preflight-4: ran

這份計劃從總綱 [[Projects/CSharp測試守衛_計劃]] 拆出(拆分裁定:編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核;規格見 `governance/review-reports/CSharp測試守衛/split-spec.md`;總綱迴圈的 `loop rewrite` 紀錄 note 列了三份的順序)。照派工,先等 [[Projects/CSharp測試屬性共用清單_計劃]] 過閘(2026-12-07 r3 處置閘 PASS,編排者裁照閘收)再開這份。

## 開審前排乾與前掃(2026-12-07)

排乾:refcheck missing 2(`configs/ast-grep/csharp-choice/` 只在選擇點那批;`configs/ast-grep/csharp-test-guard/sgconfig.yml` 是計劃自己要新增的,已知);prose-lint 0;pitfalls --check 有節(命中類 payment、external-send、prod-irreversible,計劃逐類寫了已排除);spec-gate rc0。

前掃(sonnet 一席,只讀只報;四類清單,另加一題「比對那半取用測試屬性名規則的每一處」)命中 22 條。①②③ 類直接修真檔;④ 語意類修真檔並在下表留改前→改後;#8 碰到「測試屬性名規則的單一來源」這個跨計劃的核心裁定,升成指定題 O1 交席位判;#16 不改。修正由改稿代理照清單做、編排者讀 diff 核對。

| # | 類 | 命中 | 處置 | 改前 → 改後 |
|---|---|---|---|---|
| 1 | ③ | 含空字元的檔一邊歸 `cs-unreadable`(`encoding`),一邊 S38 歸 `tq/unparsable` + `cs-parse-error`;`_choice_decode` 只驗嚴格 UTF-8,NUL 合法 | 修真檔 | 範圍 1 第 2 步、範圍 8「或含 NUL → `cs-unreadable`」→ 拿掉,寫明含 NUL 照 S38 |
| 2 | ④ | 暫存前綴寫在 `_choice_scan` 不在 `_choice_pack_cfg`;`_lint_new_clean_stale` 只認 `lumos-lint-*.sarif` 一般檔與 `.lumos/lintbase-*`,不處理系統暫存區目錄 | 修真檔 | 「沿用既有殘骸清理認得的前綴…不另開」→「新開比對專用前綴由 `_choice_scan` 參數帶入,`_lint_new_clean_stale` 加系統暫存區目錄分支」;S40 同步 |
| 3 | ④ | `_ChoiceCsRun.run` 不登記 `_LINT_WT_REG`;`temps` 只刪檔;`_lint_wt_begin` 無條件 `signal.signal`,只能在主執行緒 | 修真檔 | 「結果夾與掃描暫存夾都登記…(跟 `_ChoiceCsRun` 一樣)」→「掃描暫存夾登記單槽 `work`(跟 `_choice_scan` 一樣;外層已在工作樹模式時不覆蓋,只靠 `finally`)」;S39「兩條執行緒」→「兩個子程序並行」 |
| 4 | ④ | 逐函式清單漏 `_choice_scan`、`_choice_scan_batch`,`_choice_sg_run` 的 `rss` 失敗是自由文字卻列在沿用 | 修真檔 | 清單補三個函式,`_choice_sg_run` 改帶種類(`_ChoiceUnverifiable.kind`) |
| 5 | ④③ | `_ChoiceCsRun.run` 是跑測試讀 TRX,屬綁定測試那份,拆分時殘留在這份 | 修真檔 | 範圍 2 那條與〈落地順序〉依賴項刪掉 |
| 6 | ④ | `_codeloop_lint_new_step` 現在沒有擋下事件,`blocked-cs-candidate` 是淨新增;不在 `_GOV_LOCAL_PAIRS` | 修真檔 | 「不再只經…記」→「新增:每筆擋下的 C# 候選記一筆,記版控治理帳」 |
| 7 | ④ | `_unseen_files` 只收副檔名集合,`cmd_test_guard` 那處沒有 `_lint_new_guard` 結果 | 修真檔 | 「改成只扣 `_lint_new_guard` 結果帶回的比過清單」→「呼叫端集合不含 `.cs`,另加 `seen_files`;兩處各用 `_tg_analyze_full`、`_lint_new_guard` 帶回的清單」 |
| 8 | ④ 核心 | 比對那半取用屬性名規則的處所:第 1 步 `git grep -E` 的前綴、`Attribute` 尾、邊界是 POSIX 另寫;跳過屬性、`[TestClass]`、資料列屬性名各自判 | **不改,升指定題 O1** | — |
| 9 | ② | 第 1 步取出的類別名若帶 `Attribute` 尾,交給額外名字參數後認不到 `[MyFact]` | 修真檔 | 第 1 步補「取出時去掉 `Attribute` 尾」,第 3 步點名選填參數、寫明 YAML 只切方法、名字判斷全在 Python;S42 加一列 |
| 10 | ② | 「規則代號一律 `tg-`」與語法錯誤規則 `syntax-error` 衝突 | 修真檔 | 改成「除語法錯誤規則(沿用 `syntax-error`)外一律 `tg-`」 |
| 11 | ③ | 〈回退〉第 9 步漏列兩條 REVISIT;〈落地順序〉那行只認 `done` | 修真檔 | 補列兩條;`when-status` 改 `done\|superseded` |
| 12 | ③ | `git grep` pathspec `'*.cs'` 大小寫敏感,與「副檔名大小寫不分」、S45 衝突 | 修真檔 | 改 `':(icase)*.cs'` |
| 13 | ③ | 宣告檔一處說進 `consumed`、S41/S49 說只有測試檔進 | 修真檔 | 宣告檔單獨計 `stats`、不進 `consumed` |
| 14 | ③ | S8 條款比範圍 4 清單窄 | 修真檔 | 補 `Skip.IfNot`、`Assert.SkipUnless` |
| 15 | ② | 〈用詞與出處〉引工作十、十三、十七,內文沒引 | 修真檔 | 加註內容已搬到讀結果檔那份 |
| 16 | ② | `[[Projects/CSharp選擇點回指_計劃]]`、`Systems/csharp規則包` 主線不存在 | 不改 | 計劃前提已寫明,那批合進主線後解析 |
| 17 | ② | 範圍 10 改的標準文件家是 `Systems/test-quality-cli`,`lands_in` 沒列 | 修真檔 | `lumos append` 補 `Systems/test-quality-cli`;改稿代理另補 `Systems/pitfalls-code-loop`(範圍 9 改的 `_codeloop_*`、`_cl_say_*` 歸它管),編排者核對 `Systems/pitfalls-lint-adapter` 的分工說明後採用 |
| 18 | ② | 範圍 1 轉述共用清單的規則少了 `global::` 與名字後邊界 | 修真檔 | 改成「照共用清單範圍 1,不在此重述」 |
| 19 | ① | 分級表沒名字、「資料列」沒名單、範圍 7 乙「排除測試檔」判法未說 | 修真檔 | 分級表 `_TG_CS_RULE_LEVELS`;範圍 6 列資料列屬性名單(不確定的不列並寫明);乙直接取第 2 步的「是否測試檔」 |
| 20 | ④ ⚠ | `metaVariables.multi` 是否含分隔符,唯讀判不了 | 修真檔 | 補「只取引數節點、濾掉分隔符,規則包樣本加一個 HIT 核對」 |
| 21 | ④ ⚠ | 「git grep -E 不認 `\b`、`\s`」只在部分平台成立 | 修真檔 | 改「在部分平台(macOS 系統正則)不認」,判法不變 |
| 22 | ④ | `_lint_new_clean_stale` 在沒宣告檢查工具的專案走不到 | 修真檔 | 清理呼叫放進 C# 掃描入口自己;S40 那列改成沒宣告工具的專案 |

前掃逐項驗過、對得上的現況宣稱(節錄):`_TG_SRC_EXTS` 與它的讀者、`_tg_kind`/`_tg_kinds`、`_tg_cand` 指紋、`_tg_analyze` 截止時間、`_lint_new_off` 與 `_lint_new_guard` 結果鍵、`_gate_event` 的 `extra`、讀檔上限常數、選擇點那批 `_choice_scan_parse`/`_choice_scan_one`/`_choice_scan_each`/`_choice_decode`/`_choice_binary_changed`、第 1 步 `git grep -E` 全文是常數的超集、〈要人裁〉與條款對照的引用。

指定題(交席位判,前掃不處理):
- O1:即上表第 8 條。編排者前提:比對那半只能透過 `_cs_test_attr_pattern()`(子一定案的單一函式)取用測試屬性名的正則,不准自己複製一份樣式。

## 席位收貨(六席全部交回後一次寫入)

審材:`r1-snapshot.md`(sha256 12b49ec9abc30cc8fedd19a28e04a41a6ab345e1aa08df5df032f9bda1a23129,642 行;LUMOS-SPEC `3ab1dad5097be0a49c8d489ccfb5d6524fa08d93`)。新迴圈第一輪,派全新六席。

席位與報告(全部 sonnet;外家未派,結論是「只有同一家模型審過」):正確性 7 條(major 4)、邊界 12 條(major 3)、整合 11 條(major 5)、資源併發 8 條(major 2)、回滾 13 條(major 3)、架構對齊 13 條(major 3)。共 64 條,major 20。

圖譜鏡頭:派工前一刻暖鏡頭,逐席依序派;六席逐字稿都有「lumos 自動附加」段(各 2 處)。派工詞帶編排者前提(只能經 `_cs_test_attr_pattern()` 取用測試屬性名正則;子一效能形狀歸子一)與「`git grep` 帶路徑限制、排除 `governance/review-reports/`」。

收貨四道:
- report-normalize:六份已是正規化格式。
- quote-check:六份全數錨定。
- refcheck:正確性、整合、資源併發、架構對齊 missing 0;邊界 missing 1(`configs/ast-grep/x/samples/` 是舉例路徑);回滾 missing 2(`configs/ast-grep/csharp-test-guard/` 與其 `sgconfig.yml` 是計劃要新增的,已知)。
- seat-check:派工單沒列材料清單,vacuous 豁免(只觀測)。

臨時目錄:正確性席與架構對齊席自報建過臨時目錄;六席交齊後編排者 `lsof +D` 確認沒有程序開著,用字面路徑刪掉整個迴圈臨時目錄 `/tmp/lumos-seat-work/CSharp測試比對`。

編號:C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾,A=架構對齊;數字照各席報告的條目序號(架構對齊照 F 序號)。

### 編排者重現(佐證通道)

| id | 席位宣稱 | 重現 | 結果 |
|---|---|---|---|
| B2 | 沿用選擇點的 `syntax-error` 規則會把合法 C# 判成剖不出 | 選擇點那批 `cdd0f361d:configs/ast-grep/csharp-choice/rules-syntax/error.yml` 原樣放進臨時規則包,ast-grep 0.51.2 掃三支合法測試方法 | HIT:3 筆命中(`(count) - 1`、`a < b, c > d`、`(a) + b`);規則只留 `kind: ERROR` 時 0 筆 |
| R2 | 回傳碼 ≥2 是工具或設定壞,不是剖不出 | 同一臨時規則包:有語法錯誤的 `.cs`(`class D { void M( { }`)只掛 ERROR 規則跑 → rc;規則 YAML 打錯欄位名跑 → rc | HIT:語法錯誤檔 rc=0;規則壞 rc=8 |
| R1 | 自訂屬性名組成的 `git grep -E` 樣式太長會失敗 | 臨時 git 庫,`git grep -l -E '\[(Name0_Fixture\|…)'` 名字數 3800/4000/6000 | HIT:63493 字元 rc=1;66893 字元 rc=128(`fatal: command line, …`);100893 字元 rc=128 |
| B3 | 檔案範圍命名空間節點不包住後面的類別 | `namespace A.B;` 加 `class C { void M() {} }`,規則 `kind: file_scoped_namespace_declaration` | HIT:節點範圍只到第 0 行 |
| I1 | 推主線或沒宣告測試平台時,誠實層整格不印 | 讀主線 `scripts/lumos` 的 `_codeloop_unseen_step`:`decl is None` 與 `on_ml` 都 `return None`;`_cl_say_lint_guard_notes` 只印 warn 模式新告警、guard 沒跑完、空樹起點候選 | HIT |
| RB3、R5 | `_choice_scan` 的 `bad` 改成元組會打到選擇點呼叫端 | 選擇點那批 `cdd0f361d:scripts/lumos` 的 `_choice_compute`:`bad.update(bad_l)`,再 `res["unverified"].append((rel, bad[rel]))` 當文字存 | HIT |
| A1 | 既有批次讀取已有先問大小、超限不讀、總量上限 | 讀主線 `_nodehome_cat_blobs_capped` 說明:「上限放在批次讀取這一層,不另起查法」 | HIT |
| C4 | 跳過引數清單比原型少 `Explicit=` | 快照範圍 4 無條件屬性那句只列 `Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=`;原型 `SKIPARG` 含 `Explicit`(refcheck ok) | HIT |
| B1 | 「改到」(a) 與 S32 預期值表 `using` 列矛盾 | 快照範圍 8「改到」(a) 與預期值表 S32 第一列後半「只改檔頭的 `using` → 只有 `unseen`」 | HIT(照 (a),新版剖不出時新版任一新增行都落在剖不出那一版) |
| I5、RB1 | RETIRE-IF 要量每個推送範圍,卻只從擋下事件取範圍 | 快照 RETIRE-IF 那段:前句「每個推送範圍重跑」,後句「推送範圍從擋下事件的 `range_start`、`range_end` 取,不事後重算」;只提醒的推送沒有事件 | HIT |

其餘條目是讀計劃本文或席位附的 file:line 就能確認的缺漏與矛盾;編排者逐條讀過快照原句(C1 範圍 3 只寫「同一句斷言」沒有配對規則;C2 範圍 5「只判新寫的或本體這次改過」;I4 範圍 9「指紋算法不變」而 C# 的 `ident` 只有 `tq/unparsable` 定義)。C6、B12 的 `#if`/`#elif` 語法樹形狀是席位實測,編排者沒重跑;失敗方向已寫明。

### 判讀

- 觀察與判準分開:
  - O1(C3、I3):觀察成立。判準:不擴共用清單已定案的 `_cs_test_attr_pattern()`;這份另加一個名字化簡函式(只用字串操作:去 `global::`、命名空間前綴、`Attribute` 尾),範圍 4、5、6 與第 1 步的確認步驟共用;逐方法判是不是測試屬性改走 `_cs_test_attr_pattern(extra)` 對「名字 + `]`」做 `re.match` 並要求比到名字結尾,不另寫樣式。`[TestClass]` 衍生屬性不寫成已知限制(方向是擋下類誤報),第 1 步同一次搜尋一起收繼承 `TestClassAttribute` 的類別名。
  - R1 觀察成立,判準不採「名字設上限」為主:主因是第 1 步把測試基底類別(`CoreTest<Y>`)也當成自訂屬性。改成基底型別化簡後必須是已知測試屬性名(常數或已收的自訂名)才收;C# 規格裡屬性用法會自動補 `Attribute` 尾(下方〈先查世界〉),所以宣告端的類別名也必須以 `Attribute` 結尾才收。名字數與樣式長度另設上限,超過時那批檔記 `unseen`,不記比對出錯。
  - R2 觀察成立:剖不出只由 ERROR 節點命中判;回傳碼 ≥2 一律是工具或規則包問題,歸 `cs-no-tool`(子類 `rc`),只報不擋,不分 1 支或多支。這也讓 R2 指出的「1 支擋成剖不出、2 支擋成沒跑完」語意不一致消失。
  - B2 觀察成立:這份的語法規則只放 `kind: ERROR`,不沿用選擇點那批的檔;規則 id 照舊 `syntax-error`;規則包樣本加 `(count) - 1` MISS。
  - B1 觀察成立。判準:不改條文(改條文要嘛回到已否決的丙版),改預期值表 S32 第一列後半:新版剖不出時只改 `using` 也算改到(與兩版都剖不出那列同向)。
  - 測試檔判法(I2、A2、A3、B4、B5、R7、B10):三席從三個方向點到同一件事。判準:`.cs` 不進 `_TG_SRC_EXTS`(另立 C# 自己的副檔名常數,照選擇點「每格自己回報看過的副檔名」);誠實層作弊比對那格的 `.cs` 不經 `_unseen_files`,完全由 C# 比對回報(帶原因代碼、`kind` 用比對的內容判法);沒有測試屬性的 `.cs`(輔助檔、正式碼)不逐檔列,只留 `_TG_LIMITS` 一句「.cs 正式碼不比」。分類先用寬鬆解碼判有無測試屬性(屬性名是 ASCII),判成測試檔才嚴格解碼;路徑一律 `nfc()`。
  - I1:判準照席位:放行與擋下路徑都由 `_cl_say_lint_guard_notes`(擋下路徑由 `_cl_say_lint_block` 呼叫同一段)印 C# 的 `notes` 與 `unseen`,不依賴 `_codeloop_unseen_step`。
  - I4:判準照 Kotlin 帶改動內容的做法,逐規則定 `ident`,S25 加一列「放行後出現不同改動不被預先放行」。業界 SARIF 結果比對也以規則加位置內容雜湊判同一條(下方〈先查世界〉)。
  - 量測與事件(I5、RB1、RB5、RB11、R6、A6、RB9):判準不採「每候選一筆擋下事件」:改成每次比對有 C# 結果就記一筆彙總事件(kind 不帶語言、`extra.scope` 標 C#,帶範圍、各規則候選與提醒筆數、指紋清單設上限),擋下與只提醒的推送都有帳;RETIRE-IF 與七類到期重看改讀這個事件、逐規則算放行比例、`tq/unparsable` 另算;量測讀整本版控治理帳,不用只讀檔尾的度量讀取器。
  - 回退(RB2、RB3、R5、RB4、RB6=I8、RB7、RB8、RB10、RB13):`_choice_scan` 的 `bad` 不改形狀,種類用新的選填參數帶回,選擇點呼叫端與它的測試不動;〈回退〉補共用件逐項去留表;`_lint_new_clean_stale` 的系統暫存區分支用一個前綴元組,兩份兄弟各加一個元素、回退只拿掉自己那個。
  - A1、A4:分類讀取改用既有 `_nodehome_cat_blobs_capped` 分小批呼叫,不另寫串流讀取;讀取額度併成一個。這也解掉 R3(先問大小、超限不讀)。
- 重複報的同一件:C3=I3(O1);I2=A3≈B5≈R7(測試檔判法);I5=RB1(量測);I8=RB6(兩份共用清理函式);R5=RB3(`bad` 形狀);R6≈RB11≈A6(事件筆數與形狀);R4≈A8(時限常數名)。

### 先查世界

新迴圈第一輪,沒有連兩輪的組,不寫方向行。

- 組一(屬性名化簡與自訂屬性;C3、I3、R1、B6、I11):
  PRIOR-ART: C# 規格〈Attributes〉寫屬性用法可寫或省略 `Attribute` 尾,編譯器查名字時兩種都試(https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/language-specification/attributes);CS1614 文件寫明 `name` 與 `nameAttribute` 同時存在時會模稜兩可(https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/compiler-messages/cs1614);Roslyn `QuickAttributeChecker` 也是名字原樣與加尾各比一次(https://source.dot.net/Microsoft.CodeAnalysis.CSharp/Symbols/Source/QuickAttributeChecker.cs.html)。採用:化簡函式去尾後比;宣告端類別名要以 `Attribute` 結尾(命名慣例,https://msdn.microsoft.com/en-us/library/w875ab50(v=vs.71));不採:做完整符號解析(要編譯器)。
- 組二(規則包與掃描器;B2、B3、R2、R4、B9、R3、A1、A4、A8):
  PRIOR-ART: ast-grep 文件寫明回傳碼非 0 來自 `error` 等級規則命中(https://ast-grep.github.io/guide/project/severity.html 、https://ast-grep.github.io/reference/cli/scan.html);編排者實測規則壞 rc=8、語法錯誤檔 rc=0。採用:剖不出只看 ERROR 節點命中,回傳碼 ≥2 歸工具問題。
- 組三(判讀規則;C1、C2、C4–C7、B1、B11、B12、I4):
  PRIOR-ART: NUnit `TestCaseAttribute` 有 `Explicit` 屬性(https://docs.nunit.org/api/NUnit.Framework.TestCaseAttribute.html);xunit v3 `[Fact]`、`[Theory]` 有 `Explicit`(計劃已引 https://xunit.net/docs/getting-started/v3/whats-new)。結果比對:GitHub code scanning 用 SARIF `partialFingerprints`,以規則加位置內容雜湊判兩筆是同一條(https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support)。採用:`Explicit=` 進無條件跳過引數;`ident` 帶改動內容。
- 組四(誠實層與測試檔判法;I1、I2、A2、A3、B4、B5、R7、B10、A11):repo 內查證(選擇點 `_choice_seen_exts` 每格自己回報副檔名),沒有對外查。
- 組五(量測、事件與回退;I5、RB1–RB13、R5、R6、A6、I8、A5、A7):repo 內查證,沒有對外查。
- 組六(文件同步與其他;I6、I7、I9、I10、A9、A10、A12、A13、B7、B8、R8):repo 內查證。

### 處置

64 條:折 60 條;放行 4 條(都是 minor,本輪雖有 major,散文設計審不受「major 輪 accepted 必空」限制):
- A5(選擇點 `lumos-choice-` 暫存夾沒人收殘骸):選擇點那批的舊帳,不在這份範圍;這份的前綴元組做法日後要加它只加一個元素。
- A9(規則包樣本自檢另用專用測試):計劃已寫理由(這份沒有型錄,`check.py --choice-pack` 要型錄),已代裁過,不改。
- A10(共用掃描器仍叫 `_choice_*`):共用掃描器是選擇點那批的,改名要動那批與它的測試,超出這份範圍。
- A12(同一 `tq/` 代號跨語言級別不同):〈用詞與出處〉已寫明是刻意的;C# 的級別在 `_TG_CS_RULE_LEVELS` 一處查得到。

### 代決(工具內部取捨,編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核)

1. O1:另加名字化簡函式,範圍 4、5、6 與第 1 步共用;逐方法判測試屬性走 `_cs_test_attr_pattern(extra)`;`[TestClass]` 衍生類別由第 1 步同一次搜尋收。
2. 自訂屬性只收「宣告類別名以 `Attribute` 結尾、基底化簡後是已知測試屬性名」的;名字數與樣式長度設上限,超過記 `unseen`。
3. 回傳碼 ≥2 一律歸 `cs-no-tool`(子類 `rc`),只報不擋;剖不出只看 ERROR 節點。
4. 語法規則只放 `kind: ERROR`,不沿用選擇點那批的檔。
5. S32 第一列後半改成「新版剖不出時只改 `using` 也算改到」。
6. `.cs` 不進 `_TG_SRC_EXTS`;誠實層 `.cs` 全由 C# 比對回報;分類先寬鬆解碼判屬性,判成測試檔才嚴格解碼。
7. 每次比對記一筆彙總事件(kind 不帶語言),取代每候選一筆;量測逐規則算、讀整本版控治理帳。
8. `_choice_scan` 的 `bad` 不改形狀,種類用選填參數帶回。
9. 分類讀取用 `_nodehome_cat_blobs_capped` 分小批,讀取額度併成一個。
10. 斷言配對:分組鍵是斷言頭加「期望值與訊息以外的引數」,組內扣掉一字不差的、照順序一對一消耗。
11. 「改過」包含本體、方法屬性與修飾、類別屬性與修飾、`#if` 包覆。
12. C# 比對不看專案有沒有宣告 C# 測試平台(跟 Kotlin 比對一樣),不照選擇點的宣告與生效日閘,理由寫進〈不做〉(A7)。
13. 逐語言關閉開關不做,寫回頭條件。

### 折入後核對(改稿代理交回後)

- 六組都折進計劃,只改了計劃一支檔;frontmatter 用 `lumos append` 加 `Systems/pitfalls-lint-adapter`、`Systems/規格閘` 兩項 lands_in。編排者重跑:lint 0;spec-gate rc0(條款 49 條,綁定測試尚未寫);refcheck missing 2(`configs/ast-grep/csharp-test-guard/sgconfig.yml` 等計劃要新增的,已知);prose-lint 0。編排者抽查計劃全文:`blocked-cs-candidate` 只剩〈原計劃條款對照〉與〈審計修正紀錄〉的改前說明;「回傳碼 ≥2 → `cs-parse-error`」的舊說法已無殘留;`seen_files` 照下面第五點的改寫保留。
- 改稿代理照程式核對後改寫、編排者讀過採用的幾處:
  - `t_lint_new_test_guard_failure_blocks` 替換 `m._tg_analyze` 是 4 處(各配一處還原),不是席位說的 6 處。
  - `_choice_binary_changed` 在函式裡用 `endswith` 比副檔名,呼叫端先 casefold 繞不過,改成加大小寫不分的選填參數(選擇點預設行為不變)。
  - C# 剝法入口寫成 `_strip_c_comments(…, csharp=True)`(`_cs_strip_spans` 是它的掃描本體)。
  - 事件的 `fp` 取 `_tg_cand` 的 `key` 欄位。
  - 誠實層:光是「`.cs` 不進 `_TG_SRC_EXTS`」會讓 `_unseen_files` 把每支 `.cs` 都列成沒比過,跟 C# 自己的 `unseen` 重複;所以有 C# 比對結果時呼叫端傳聯集(含 `.cs`)、`.cs` 全由 C# 回報,沒有結果時照舊只傳 `_TG_SRC_EXTS`(代裁二十二的行為保留)。這與〈判讀〉「`.cs` 不經 `_unseen_files`」同向,只是實作手段不同。
  - 寬鬆解碼:帶 BOM 的 UTF-16 用 latin-1 判不到屬性名(S45 會失效),改成有 BOM 先照 BOM 解。
  - 規格寫「S16/範圍 5 加一列」,S16 是資料列條款,`TestClass` 衍生那列放到範圍 5 的 S11。
  - 改稿代理補的兩個值:`cs-no-tool` 另開子類 `missing`(沒裝工具,與 `rc` 分開);`unseen` 的 `kind` 另開 `unknown`(內容沒讀到、判不了的檔照列,不靜默)。編排者採用。
  - 名字數或樣式長度超過上限時歸 `cs-scan-timeout` 的新子類 `limit`。
  - 回退後 Kotlin `--json` 形狀:去留表把頂層 `notes`(空清單)與 `stats` 定為「留」,由 S30 釘。
- 改稿代理交編排者裁的一處:預篩改成只比以 `Attribute` 結尾的基底名之後,共用清單那份 S5 對比對那半寫的「常數裡每個名字都被這個樣式比中」字面不再成立(類別宣告的基底清單一定寫完整類別名,C# 只在屬性用法自動補尾)。裁定(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核):不改共用清單那份(已過閘);比對那半的斷言由這份落地時補,寫成「常數裡每個名字加 `Attribute` 尾都被比中」,共用清單 S5 本來就寫明比對那半的斷言在比對那份落地時補;這份〈審計修正紀錄〉已記。實作後代碼審對照兩份時以這份的寫法為準。
- 改稿代理跑 spec-gate 時,工具往 `docs/.canary-log.jsonl`、`docs/.governance-log.jsonl` 追加了留痕(其中一筆是第一次跑時出處欄缺漏的 `sources-missing`,修好後重跑通過),照工具行為留著。
