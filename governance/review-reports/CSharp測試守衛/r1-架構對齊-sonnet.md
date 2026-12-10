severity: major

整份設計大方向跟專案現有做法一致,有兩處會讓人在兩套寫法之間猜。第一處是綁定測試讀結果檔另寫了一套,沒有借選擇點那批已有的跑法與比對。第二處是 ast-grep 掃描器只說「照選擇點那一套」,沒說借用或抽共用。

## 1. 分層與依賴方向

**對齊的部分**
- 規則包放 `configs/ast-grep/csharp-test-guard/`,樣本放 `samples/`,只負責「怎麼切」,判讀留在 `scripts/lumos`。
  - 這跟 `kotlin-choice/` 與 `csharp-choice/` 的放法一致:規則與樣本分目錄,樣本夾平放,自檢寫成 `test_lumos.py` 裡的測試。
  - 對照:`lumos-csharp-l2b` 的 `configs/ast-grep/csharp-choice/`、`lumos-csharp-l3` 的 `configs/ast-grep/kotlin-choice/`。
- 起訖取法、指紋、放行、讀檔上限、`_tg_changes` 與 `_tg_test_rules` 都沿用。
  - 對照:`lumos-csharp-l3` 的 `scripts/lumos:57580`(`_TG_MAX_*`)、`:58339`(`_tg_changes`)、`:58516`(`_tg_test_rules`)。
- `_tg_rb_entry` 另開常數,不跟 `_TG_SRC_EXTS` 共用。
  - 對照:`lumos-csharp-l3` 的 `scripts/lumos:59146`。
- `.cs` 在 `_tg_kinds` 之前分流,並自己套 `_RULEPACK_SAMPLE_RE`。這點處理得對,因為 `_tg_kind`(`:57597`)只認 `.kt` 與 `.java`。

**不對齊 A:綁定測試讀結果檔另寫一套**

選擇點那批已有完整的一條線:
- `_ChoiceCsRun.run`(l2b `scripts/lumos:29810`)負責每次新建暫存夾、帶語言表 `run_env` 的 `VSTestLogger` 與 `VSTestResultsDirectory`、讀完刪除。
- `_choice_trx_read` 負責讀結果檔。
- `_choice_cs_bound_hit`(`:29726`)負責判斷結果檔的一筆算不算綁定的那支。
- `_choice_cs_no_result` 與 `_choice_trx_limit_note` 負責講沒結果的原因。

計劃範圍 10 只說沿用 `_choice_trx_read` 的上限數字。
- 暫存夾與環境變數:另寫一份,沒說借語言表 `run_env`。
- 命中比法:新訂「方法名整個相等,至少一筆通過」。
- 同名處理:實務隱患寫「兩個類別有同名方法時,任一個通過就算」。選擇點在對到兩個以上類別時要求全部執行過(`_choice_cs_bound_hit` 與 `_choice_cs_no_result` 的 `all if ncls >= 2`),兩邊不同。
- 沒結果的說明:另寫一套,沒借 `_choice_cs_no_result`。

後果是同一個專案裡有兩套「綁定的測試在結果檔算不算跑過」。

另外,現有 `_RAN_EVIDENCE` 的每一列都是 `spec["re"]` 對輸出文字做比對,`_ran_evidence_check` 直接取 `spec["re"]`。見 `lumos-csharp-l3` 的 `scripts/lumos:78385`(`_RAN_EVIDENCE`)與 `:78459`(`_ran_evidence_check`)。計劃要讓 C# 那列「主控台文字不再算數」,卻沒說證據表怎麼容納第一列不靠文字的證據。

severity: major
blocking: 是 — 之後接手的人要在選擇點與綁定測試兩套「讀結果檔判跑過」的寫法之間猜,同名時的語意還不一樣。
引句:「結果檔裡方法名整個相等的那支至少一筆通過才算跑過」
佐證:
- file: `lumos-csharp-l2b/scripts/lumos:29726`
- file: `lumos-csharp-l2b/scripts/lumos:29791`
- file: `lumos-csharp-l3/scripts/lumos:78459`

**不對齊 B:ast-grep 掃描器沒指名借用**

選擇點已有 `_choice_scan`、`_choice_scan_batch`、`_choice_scan_each`、`_choice_scan_one`。
- 它們包含 `_lint_wt_resolve_tool`(工具從 PATH 解析,不吃 repo 內同名檔)、設定檔限定在工具鏈底下、`--no-ignore` 六種、`_LINT_WT_REG` 登記暫存夾、SIGTERM 收尾。見 l2b `scripts/lumos:83108` 到 `:83213`。
- 但 `_choice_scan_parse` 綁死選擇點的 choice、arid、error 三類,規則包設定檔也來自 `_CHOICE_LANGS[lang]["pack_cfg"]`。

計劃寫「照選擇點那一套」「照 `_choice_scan_each` 的做法」。這些話既可讀成借用,也可讀成另寫一份。另外實務隱患寫「比對寫的暫存檔也要每次專用一個暫存夾」,像是自己管暫存。計劃沒寫要把掃描器抽成共用,也沒寫借 `_choice_scan_batch` 與 `_choice_scan_each` 的哪個參數化版本。這會變成第二份 ast-grep 跑法,而且可能漏掉上面那組安全防護。

severity: major
blocking: 是 — ast-grep 掃描有兩份實作,安全防護跟著分岔。
引句:「整批掃、失敗退回逐檔、結束碼 0 與 1 算掃完」
佐證:
- file: `lumos-csharp-l2b/scripts/lumos:83108`
- file: `lumos-csharp-l2b/scripts/lumos:83162`
- file: `lumos-csharp-l2b/scripts/lumos:83180`

⚠ 這一條要編排者判。C# 的 UTF-8 嚴格解碼,計劃說「借語言表 `strict_utf8`」。但 `_tg_read`(l3 `scripts/lumos:58368`)是換字元讀,計劃沒寫 C# 的內容是從 `_tg_read` 之上再解碼,還是另走一條讀 git 的路。選擇點有 `strict_utf8` 旗標可借,但 test-guard 這邊沒有先例可對。

## 2. 命名與格式

**對齊的部分**
- `tq/…` 用 kebab-case(`tq/file-removed`、`tq/skip-conditional`、`tq/not-run-tfm`、`tq/data-row-changed`),跟 `_TG_WHY` 的 `tq/too-large`、`tq/test-removed` 同形。見 `lumos-csharp-l3` 的 `scripts/lumos:58299`。
- 條款用 `[S N] [scope:N] [test:…]`,`REVISIT:日期` 與 `REVISIT:[when-status:…][by:…]` 的寫法,跟專案紀律一致。

**不對齊 C:原因代碼的形狀不同**

`cs_parse_error`、`cs_too_large`、`cs_unreadable` 是 snake_case 加語言前綴,不帶 `tq/`。同一件事在 Kotlin 是 `tq/too-large`、`tq/unreadable`、`tq/unparsable`,而且計劃自己也讓 `tq/unparsable` 與 `cs_parse_error` 並存。這樣同一個條件有兩種代碼寫法。結構對,只是命名不一致。

severity: minor
blocking: 否 — 只是命名與格式不同,結構沒錯。
引句:「原因代碼三個:`cs_parse_error`(語法樹有錯誤節點)」
佐證:
- file: `lumos-csharp-l3/scripts/lumos:58318`
- file: `lumos-csharp-l3/scripts/lumos:58320`

**不對齊 D:同代碼不同語意**

`tq/assert-weakened`、`tq/no-assertion`、`tq/test-removed`、`tq/not-run` 沿用 Kotlin 的代號,但語意不同。
- C# 的 `tq/test-removed` 是檔內淨減少才報,Kotlin 是任何一支不見就報。
- `tq/not-run` 多了 `reasons` 清單。

說明文字表 `_TG_WHY[rule]` 只用規則名當鍵,計劃另給 C# 版說明,卻沒說鍵怎麼擴。結構上先靠分級表(語言, 規則)撐住,所以只算命名層的不一致。

severity: minor
blocking: 否 — 同代碼異義,但計劃已用說明文字與分級表標清楚。
引句:「跟 Kotlin 共用的代號(`tq/assert-weakened`、`tq/no-assertion`、`tq/test-removed`、`tq/not-run`)說明文字另給 C# 版」
佐證:
- file: `lumos-csharp-l3/scripts/lumos:58299`

**不對齊 E:測試函式名前綴**

比對的既有測試前綴是 `t_tq_guard_*`,例如 `t_tq_guard_skips_rulepack_samples`(`lumos-csharp-l3/scripts/test_lumos.py:133813`)。選擇點的 C# 測試前綴是 `t_cs_choice_*`,綁定測試前綴是 `t_bound_tests_*`。計劃用 `t_tg_cs_*` 與 `t_csharp_*`,是第三種前綴。

severity: minor
blocking: 否 — 只是命名,測試仍能找到、能綁。
引句:「[test:t_tg_cs_recognized_by_content]」
佐證:
- file: `lumos-csharp-l3/scripts/test_lumos.py:133813`

## 3. 第二種做法

除了 A 與 B,其餘三處是新形狀:

- **只提醒清單。**
  - 現況:計劃自己寫「沒有只提醒通道」。專案裡的「不擋」只有兩種,一是新增告警閘設成 warn,二是 Kotlin 規則包的 `rules-hints/` 這種目錄分級,但它屬於 lint 規則,不是 test-guard。
  - 計劃新增:`--json` 的 `notes` 欄位、(語言, 規則)→擋或提醒的分級表,以及 `reasons`、`filter:"B"` 欄位。
  - 這是上級裁定的需求,但形狀沒有 test-guard 先例可對。不確定算不算第二種做法。
- **`unseen` 的語意被拉寬。**
  - 現況:`unseen` 原本是「宣告的語言、沒有檢查工具看」。見 `lumos-csharp-l3` 的 `scripts/lumos:88230`(`_unseen_files`)與 `:88301`(`_unseen_guard_lines`)。
  - 計劃新增:C# 比對自己產生「看了但剖不出、太大、讀不出」的 `unseen`,帶原因代碼,不經 `_unseen_files` 篩選,再併進放行小結那一格。
  - 同樣的情況在 Kotlin 是 `tq/too-large`、`tq/unreadable`、`tq/unparsable` 候選。這是裁定造成的分歧,同一個 `unseen` 清單有兩個來源。
- **判讀工具。**
  - Kotlin 的函式切法與斷言判讀是正則(`_tg_functions` 與 `_TG_ASSERT_RE`,l3 `scripts/lumos:57765`、`:57815`)。C# 改用 ast-grep 切。
  - 現有 WHY 寫「不選:另開 ast-grep 規則包……同一件事不開第二套判讀」。計劃已在〈舊否決比對〉明寫繞開、不翻案,理由是 C# 沒有現成切法,且規則包只負責切。
  - 這是有意識的分界,不算偷渡,但仍是 test-guard 的第二種切法。

以上三條:鄰居本身沒有可對的既有做法,或已有明文裁定。我不硬判,都標 ⚠ 交編排者。

## 4. 落點合不合理

- **`Systems/test-guard`**:58 行、約 19.7KB,負責範圍已含「測試函式切法與斷言判讀、各條 tq/ 規則與指紋」。計劃只在這裡補 WHY 行,放在這篇合理。
- **`Systems/bound-tests-gate`**:186 行、約 54.9KB,現有 18 行 KEY 與 1 條合約,管 3 支檔,內容正好涉及 `_RAN_EVIDENCE`、`_SKELETON_RUN_CMD` 與 dotnet 尾巴的舊 KEY。改寫舊文字放在這篇合理。但「不負責各道閘自己的判定」,所以結果檔讀法與選擇點共用的那部分,應指向選擇點那批所在的節點,不要把讀法複製進來。這跟不對齊 A 是同一個問題。
- **新開 `Systems/csharp測試守衛規則包`**:跟專案現有做法略有差異。
  - Kotlin 把 `kotlin-android` 與 `kotlin-choice` 兩個規則包放同一篇 `kotlin規則包`,約 62KB、167 行。
  - 選擇點那批的 C# 規則包在 `Systems/csharp規則包`,responsibility 寫「C# 選擇點的 ast-grep 規則包」,範圍限定在選擇點。
  - 新開一篇的理由成立(`csharp規則包` 範圍是選擇點專用),但命名與落點跟 `kotlin規則包` 慣例不同。
  - 計劃也沒提到 `csharp規則包` 已存在,只在選擇點那批,還沒進主線。
  - 鄰居本身不一致,我標 ⚠ 交編排者判。

不對齊共 5 條,其中 major 2 條

(另有 ⚠ 4 條,不計入條數:`strict_utf8` 讀法、只提醒清單與 `unseen` 語意、判讀工具分歧、規則包節點的拆分。)
