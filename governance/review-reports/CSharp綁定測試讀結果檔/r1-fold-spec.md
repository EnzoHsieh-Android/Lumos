# r1 折入規格(CSharp綁定測試讀結果檔)

改 `docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md`。席位原報告在同目錄 `r1-*-sonnet.md`,判讀與代決在 `r1-intake.md`〈判讀〉〈代決〉;本規格與它衝突時以本規格為準並回報。

改檔一律用 Edit 工具;frontmatter 只准用 `python3.14 scripts/lumos set/append` 改;不准用 python、sed、Write 改計劃檔。程式行號不寫進筆記(寫函式名)。條款句式照既有 `當…時…應…不得…` 加 `[test:]`;新條款綁本篇既有測試名(`t_bound_tests_cs_*` 那幾個),不新增測試名。每改一處,計劃裡同一件事的其他出處(摘要、白話、範圍、〈現況〉、〈實務隱患〉、〈不做〉、條款、預期值表、〈回退〉、〈落地順序〉、〈依賴項〉、RETIRE-IF、〈到期重看〉、〈依據來源〉、〈用詞與出處〉、〈舊否決比對〉)一起改到一致。〈審計修正紀錄〉加一段「r1 設計審(2026-12-07)」逐組條列,代決項寫明「編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核」。

## 組一 不借 `_ChoiceCsRun.run`(C1、B3、I3、R1、RB3、A1;O1)

- 範圍 1 刪「整套借選擇點那批的 `_ChoiceCsRun.run`」;改寫成:只借語言表 C# 列的 `run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_test_ref_method`、`_choice_cs_no_result`(以及組三說的判定表要用到的);`_one` 自己用 `tempfile.mkdtemp(prefix=_BOUND_CS_RESULT_PREFIX)` 建結果夾,把 `run_env` 裡值為 `None` 的那個變數(結果目錄)填成這個夾,呼叫 `_kill_run(..., keep_re=…, extra_env=…, started=procs)`,`finally` 刪夾。`keep_re` 寫明用什麼(開檔核對 `_ran_evidence_re` 對 C# 列回什麼;那個樣式在新判法裡不再算證據,寫明它只用來保留主控台尾巴給人看)。
- 寫一句分工:選擇點那批的結果夾跟著隔離工作樹收,綁定測試的結果夾在系統暫存區、靠同前綴清理收,生命週期不同所以各建各的;填結果目錄的方式照語言表同一個欄位。
- 理由寫:總綱〈要人裁〉第十二項代裁清單不含 `_ChoiceCsRun`;它的建構參數(期限、隔離工作樹暫存、工作樹)是 choice-kill 的概念;要補 `started`、前綴、`keep_re` 等於改別人的函式。
- 〈依賴項〉與〈現況〉刪 `_ChoiceCsRun`、`_choice_run_row`(後者靠設定檔明寫判語言,綁定測試的 C# 判定是 profile 名,含舊式預設,兩者不同)。
- 加一條預期值列(綁 S6 既有測試):平行跑兩條 C# 綁定時,一支丟例外,另一支的 dotnet 程序群組被收掉(經 `_BtProcs`)。
- 〈審計修正紀錄〉前掃 ③5 那段末尾補「r1 判:不借」。O1 這個代號在正文只能出現在〈審計修正紀錄〉,並寫明 O1 是什麼(B9)。

## 組二 原因碼走旁路字典(C2、B4、I1)

- 推翻前掃 ①2 的「結果元組加第 7 欄」:不改元組形狀,仿 `_spec_gate_judge_items` 已在用的 `tails` 旁路字典,`_run_bound_tests` 多一個選填參數(例如 `reasons=`)收 `{(node, plat, method): 原因碼}`;只有 `_bound_tests_check` 傳它。
- 讀者清單照實列:`_run_bound_tests` 的呼叫端是 `_spec_gate_judge_items` 與 `_bound_tests_check`;元組形狀不變所以兩者拆包都不用改;寫明這是為了不讓規格閘與修正關卡第 4 項跟著動。
- 全文搜「第 7 欄」「7 欄」「reason」(單數)改到一致。

## 組三 單一判定表、新原因碼、量法(C3、B1、I2、R4;A2;B5、I6、RB5;B7)

- 範圍 1 寫一張判定表(放在一處,一個函式產生原因碼與說明文字兩樣):輸入是讀取配套在不在、`_choice_trx_read` 的回傳(`files`、`rows`、`limits`)、綁定命中的筆;輸出原因碼。原因碼改成五個,優先序寫清楚:
  - `no-reader`:讀取配套沒部署(判法照前掃 ①1)。
  - `over-limit`:碰到上限且沒有其他可用的結果。
  - `no-trx`:結果夾裡一份可解析的結果檔都沒有。
  - `no-match`(名字照實作定,寫明):有可解析的結果檔,但綁的那支一筆都沒有(含零筆;篩選打錯、`#if` 排除、MTP 混合方案綁在 MTP 專案都落這裡)。
  - `not-executed`:綁的那支有筆、全部是 NotExecuted。
  寫明 `no-match` 不算新測試平台訊號。選擇點那批 `_choice_cs_no_result` 的文字照用,原因碼由這張表給;寫明兩者看同一份讀取結果,不另判一次。
- 預期值表補:w17 04 那型(兩份結果檔、零筆)→ `no-match`;結果檔有別支、沒有綁的那支 → `no-match`;S5 原本「結果夾空的」那列維持 `no-trx`。
- 事件形狀:原因計數按平台根分,例如頂層 `reasons` 寫成 `{"<root>": {"<原因碼>": 次數}}`(或每根各寫一筆,擇一寫明);`root` 不再單獨是「字串或清單」兩種型別;平台根等於 repo 根時寫 `.`。同批有非 C# 平台證不出時,`lang` 與 `reasons` 怎麼寫(只記 C# 的)寫明。
- 〈到期重看〉與 RETIRE-IF 的量法寫明:量的是接上的 C# 消費專案各自的治理帳(工具鏈沒有跨專案彙整指令,到期時人逐個專案數),去重鍵是「專案+根」;同一個提交的重跑(低風險轉高風險重跑)只算一次。
- `rglob` 混入的 `.trx`(B6):在〈實務隱患〉寫一條,處理寫明(例如只認根元素是 VSTest 命名空間的 `TestRun`,或承認並寫回頭條件,擇一;做不到就照實寫)。

## 組四 綁的那支要通過(B2;C7)

- 範圍 1 與 S1:命中綁定的筆裡,只要有一筆不是 Passed、也不是 NotExecuted,就算結束碼 0 也判紅(原因寫「結果檔記綁的那支沒通過」);只認 Passed 是「跑過且通過」,不枚舉其他值。依據寫 VSTest 結果檔記錄器的 TestOutcome 列舉(來源網址見 `r1-intake.md`〈先查世界〉組四),進〈依據來源〉。
- 預期值表補一列:指令吞掉結束碼(rc 0),結果檔綁的那支 Failed → 紅。
- S3 的 NUnit、MSTest 手驗各加兩格:參數化綁定(`[TestCase]`/`[DataRow]` 在結果檔的名字形狀,對不上就照實寫成限制)、被略過的綁定(Ignore/Inconclusive 在結果檔記成什麼)。
- 整套跑(C5):寫明整套跑也要綁的那支有命中且通過;沒命中照 `no-match`;預期值表補一列。若照程式做不到,照實寫並列進〈實務隱患〉。
- 巢狀類別(C4):寫明 `外層+內層.方法` 與 `外層.內層.方法` 兩種綁定名在篩選與命中各會怎樣,能修就在判定裡把 `+` 當段分隔,不能修就寫進說明與〈實務隱患〉;預期值表補一列。
- 同名類別其中一個被排除(C8):〈實務隱患〉寫明這個情境判綠、是已知天花板、說明教人改綁 `類別.方法`。

## 組五 只讀一次、殘骸、配套檢查、逾時(C6、R3、I4;R2;R5;R6)

- 結束碼非 0 不讀結果(已判紅);寫進範圍 1。
- S6 預期值拆成兩格:「兩條綁定共用同一個 `(root, cmd)` 時只跑一次、只讀一次」;「逾時、例外那次結果夾在 `finally` 被刪」。拿掉「讀檔次數等於不重複 `(root, cmd)` 數」那個寫不出來的斷言。
- 平行跑時 Ctrl-C 或出錯,工作執行緒的 `finally` 不保證跑到:列進「靠一天後清理收」的情境,跟 SIGTERM、SIGKILL 並列。
- 讀取配套檢查在 `_run_bound_tests` 進入工作迴圈前判一次(有 C# 綁定時),結果傳給各工作;寫進範圍 1 與 S7。
- 〈實務隱患〉逾時那條改成照實:逾時判紅、擋推送,出口是 `--skip --note`(整道閘單次);關掉建置重用後慢多少沒量過,寫一行 `REVISIT:` 帶日期(上線日起量一次大型方案)。

## 組六 回退與撤除(RB1、RB2、RB4、RB6、RB7、RB8)

- 單一平台的出口改寫成「拿掉那個平台的 `test.run_cmd`」(開檔核對沒 run_cmd 的平台不擋但寫帳);`--skip --note` 照實寫成整道閘、每次推送都要帶。〈實務隱患〉新測試平台那條同步。
- 補一行真正的撤除條件 `RETIRE-IF:`(撤的是讀結果檔這一半):例如到期抽樣 C# `unfilterable` 事件,人判誤擋多於真擋 → 退回;原本那兩條「開計劃」改標成 `REVISIT:` 或寫在〈到期重看〉,不再叫 RETIRE-IF。〈回退〉「這一半自己的 RETIRE-IF」指向新那行。
- 〈回退〉的決策翻回改成 `lumos decision-supersede`(對落地那筆)。
- 〈回退〉第 7 項:照落地後〈到期重看〉的實際樣子寫(落地那次會改成帶日期的 REVISIT,寫明回退時找哪幾行),RETIRE-IF 行與計劃筆記的狀態怎麼改寫明。
- 回退前先跑一次同前綴清理(或寫明手動刪哪個前綴的夾),再拿掉常數與清理呼叫。
- 回退後遺留的無尾巴設定(RB2):寫明會發生什麼(多數判證不出、MTP 那類可能判綠),以及工具鏈沒有消費專案名冊、說明送不到的事實;處理寫成「回退那次的說明加上一句請各專案加回尾巴」並寫明這只是盡力,寫一行回頭條件。

## 組七 提醒與說明文字(B8、A4、I5、I8)

- 推翻前掃 ④3:S8 的尾巴提醒不重用 `_CHOICE_TREAT_NO_TESTS_HINT`(它講 choice-kill 的「基準」);本篇另寫一句,以「提醒:」開頭(讓推送前掛鉤放行時也轉印),寫明從哪一個印出點出去(`_bound_tests_check` 回傳裡帶、三個呼叫端各印的現況照程式查),`--json` 時不印到標準輸出。理由寫進〈審計修正紀錄〉。
- 規格閘與修正關卡:`_spec_gate_verdict` 的弱證據固定句對 C# 要帶上原因(寫明怎麼帶);`unfilterable` 的修法指引依原因碼分(`over-limit` 教收窄篩選、`no-reader` 教 `lumos update`、`no-match` 教核對綁定名)。條款與預期值表跟著補。
- 〈實務隱患〉「容器或遠端」「自帶 `--results-directory`」兩句:寫明 `--results-directory` 已在選擇點那批的說明裡,本篇只另加「容器或遠端」一句,不重複。

## 組八 其他(C4、C5、C8 已併入組四;B6 已併入組三;B10、I7、A3、A5、A 的 `reasons` 欄名 ⚠)

- B10:帶 `reads_trx` 的列拿到 `None`(沒有已解析結果)時,`_ran_evidence_check` 回什麼寫明(判沒證據、原因 `no-reader` 或對應碼)。
- I7:範圍 2 的文件同步清單加 `Systems/測試假綠形態`(反向型四與天花板段對 C# 不再成立);`_RAN_EVIDENCE` C# 列的 `re` 註明不再算證據。
- A3:旗標名改成跟選擇點語言表一致的 `read_results`(先在選擇點那批 `cdd0f361d` 的 `_CHOICE_LANGS` 核對確實叫這個),全文替換。
- A5:`lands_in` 加 `Systems/guard-kill`(〈不做〉講了它的行為變化);範圍 2 補一句在選擇點那批 C# 說明所在的家(先查是哪篇,查不到照實寫)記「綁定測試閘是讀結果函式的第二個使用者」。用 `python3.14 scripts/lumos append` 改 frontmatter。
- `reasons` 欄名與別處 `ck` 記錄的清單同名(架構對齊 ⚠):組三改成按根分的字典後,欄名改成 `cs_reasons`(或寫明為什麼沿用),全文一致。

## 交回前自查

`python3.14 scripts/lumos lint Projects/CSharp綁定測試讀結果檔_計劃`(0 問題)、`python3.14 scripts/lumos spec-gate Projects/CSharp綁定測試讀結果檔_計劃`(rc0)、`python3.14 scripts/lumos refcheck docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md --repo .`、`python3.14 scripts/lumos prose-lint docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md`;全文搜 `_ChoiceCsRun`、`_choice_run_row`、`第 7 欄`、`reads_trx`、`_CHOICE_TREAT_NO_TESTS_HINT`,只准留在〈審計修正紀錄〉。交回列:每組改了哪幾處;預期值表新增與改動的列;照程式做不到而改寫的地方與理由;計劃總行數、條款數、預期值表列數。
