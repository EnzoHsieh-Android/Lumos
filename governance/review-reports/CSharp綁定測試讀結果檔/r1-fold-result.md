# r1 折入結果(改稿代理交回原文)

計劃已照折入規格改完，八組都折進去了。lint 0 問題、spec-gate 回 0、refcheck 缺漏 0、prose-lint 乾淨。四個只准留在〈審計修正紀錄〉的詞(`_ChoiceCsRun`、`_choice_run_row`、`第 7 欄`、`_CHOICE_TREAT_NO_TESTS_HINT`)加上 `reads_trx` 與 `O1`，正文都沒有了。

## 交回前自查

- **lint:** 0 問題。
- **spec-gate:** 回 0。風險判「高」(本來就是守衛面，加上這次 `lands_in` 多了 `Systems/guard-kill`)。條款綁的 `t_bound_tests_cs_*` 都還沒寫，所以 8 條顯示懸空，閘只提醒不擋，這在預期內。它順帶跑的相依回歸 3 支都綠。
- **refcheck:** 對上 6，缺 0。
- **prose-lint:** 原本掃到兩處「之類」，已改成具體寫法。
- **改了哪些檔:** 只有這份計劃。另外 `docs/.canary-log.jsonl` 和 `docs/.governance-log.jsonl` 多了幾行，是 lumos 指令自己寫的帳。`r1-fold-spec.md` 未追蹤，不是我建的。
- **規模:** 計劃 308 行，條款 10 條(新增 S10)，預期值表 28 列。

## 逐組改前→改後

- **組一(不借 `_ChoiceCsRun.run`):**
  - 改前：範圍 1 寫「整套借 `_ChoiceCsRun.run`」。
  - 改後：只借 `run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_test_ref_method`、`_choice_cs_no_result`，另加 `_choice_trx_limit_note` 和 `_CHOICE_TRX_NOT_FAILED`。`_one` 自己建結果夾，`_kill_run(..., keep_re=…, extra_env=…, started=procs)`，`finally` 刪夾。
  - `keep_re` 開檔核對過：是 `Passed:\s*[1-9]`，計劃寫明它只用來保住主控台尾巴給人看。
  - 補了分工句和不借的理由；〈依賴項〉刪掉那兩個名字；〈依據來源〉補一列；③5 末尾補上 O1 的定義(B9 點名)與「r1 判:不借」。
- **組二(旁路字典):**
  - 改前：結果元組加第 7 欄。
  - 改後：元組維持六個值；仿 `tails` 加選填參數 `reasons=`，只有 `_bound_tests_check` 傳。讀者清單照實列了兩個呼叫端，也寫明 `seen[key]` 是內部改成五個值。
- **組三(判定表):**
  - 改前：四個原因碼散在兩處判，事件帶「字串或清單」的 `root`。
  - 改後：一個函式、七列有順序的判定表，原因碼加成五個(`no-reader` > `over-limit` > `no-trx` > `no-match` > `not-executed`)，`no-match` 不算新測試平台訊號。
  - 事件改帶 `cs_reasons`，形狀是 `{"<根>": {"<碼>": 次數}}`，根等於 repo 根時寫 `.`；不再帶 `root`；非 C# 的證不出不進這欄。
  - 量法寫明：數各消費專案自己的帳，去重鍵是「專案+根」，同一個 `commit` 只算一次。
  - `rglob` 混進別的 `.trx`:選了「承認並寫回頭條件」。
- **組四(綁的那支要通過):**
  - 改前：至少一筆執行過就算；整套跑任一筆就算。
  - 改後：命中的筆裡有不是 Passed、也不是 NotExecuted 的就判紅；整套跑也要綁的那支命中且通過。
  - 巢狀類別：比對前把 `+` 換成 `.`。
  - S3 的 NUnit、MSTest 各加兩格手驗(參數化、被略過)。
  - 同名類別其中一個被排除時判綠，寫成已知天花板。
- **組五:**
  - 結束碼非 0 或逾時都不讀結果。
  - 讀取配套檢查改在進入工作迴圈前判一次。
  - S6 拆成兩格，拿掉寫不出來的「讀檔次數」斷言。
  - 平行跑時 Ctrl-C 或出錯，列進「靠一天後清理收」。
  - 逾時改寫成照實：判紅、擋推送，出口是 `--skip --note`；另加一行量冷建置的 REVISIT。
- **組六:**
  - 單一平台的出口改成拿掉那個平台的 `test.run_cmd`;`--skip` 照實寫成整道閘、每次推送都要帶。
  - 新的 RETIRE-IF:抽樣判誤擋與真擋，誤擋多就退回；原本兩條「開計劃」搬到〈到期重看〉。
  - 翻回改用 `decision-supersede`。
  - 〈回退〉第 7 項照落地後的樣子寫，補上狀態改 `superseded`。
  - 回退前先清一次殘骸。
  - 回退後遺留的無尾巴設定：寫明後果與工具鏈送不到說明的事實，加一行 REVISIT。
- **組七:**
  - 改前：S8 重用選擇點那批的提醒常數。
  - 改後：本篇另寫一句，以「提醒:」開頭，經回傳的 `hints` 帶出，三個呼叫端照各自現在的印法出去;`--json` 時不印到標準輸出。
  - `_spec_gate_verdict` 照 `_NAME_COLLISION_TAG` 的寫法認一個前綴標記，把原因帶出來；修法依原因碼分；新增 S10。
  - 「自帶 `--results-directory`」不再重複，只另加「容器或遠端」一句。
- **組八:**
  - `_ran_evidence_check` 拿到 None 時判沒證據，同 `no-reader`(B10)。
  - 範圍 2 加 `Systems/測試假綠形態` 兩處，以及 `re` 不再算證據的註記(I7)。
  - `reads_trx` 全改成 `read_results`(A3，已在 `cdd0f361d` 的 `_CHOICE_LANGS` 核對過)。
  - `lands_in` 用 `lumos append` 加了 `Systems/guard-kill`(A5)。
  - 事件欄名改成 `cs_reasons`。

## 預期值表新增與改動

- **新增 13 列:**
  - S1:吞掉結束碼而 Failed;整套跑;巢狀類別。
  - S5:工作十七 04 那型;有別支、沒有綁的那支;多個根加一條 Kotlin;規格閘照六個值拆元組。
  - S6:平行跑時收孤兒。
  - S7:工作迴圈前只判一次;`_ran_evidence_check` 拿到 None。
  - S10 兩列。
- **改動:** S2 改鍵名;S5 原有三列改成 `cs_reasons` 形狀，「結果夾空的」維持 `no-trx`;S6 原本那列拆成兩列，殘骸列加上 Ctrl-C;S7、S8 改寫。

## 自己決定、或照程式做不到而改寫的地方

- **S10 是新條款:** 綁的是 S5 的測試名 `t_bound_tests_cs_unproven_reason`(規格說不准新增測試名)。
- **計劃比規格多寫了一個前置旗標:** 判定表只吃 `files`/`rows`/`limits` 的話,`_choice_trx_read` 在讀取配套不在時回的空結果跟「真的沒結果檔」一模一樣，所以計劃裡讓它另吃「配套在不在」。
- **同名類別一個通過、一個被跳過**，歸進 `not-executed`。
- **判定的入口分兩條:** `_run_bound_tests` 直接叫判定表(要拿到「紅」和原因碼);`_ran_evidence_check` 只是同一張表的包裝，回 `(是不是綠, 說明)`。
- **`rglob` 混進 `.trx`:** 要只認 VSTest 的 `TestRun` 根元素，就得改選擇點那批的 `_choice_trx_read`(別人的函式)，所以選了「承認並加一行回頭條件」;MSTest 的 DeploymentItem 會不會複製檔案沒實測過，已照實註明。
- **回頭條件的寫法:** 規格說逾時那行 REVISIT「帶日期」，我照〈到期重看〉的慣例寫成 `[when-test:…][by:2027-06-30]`(落地時換成日期)，不是直接寫死日期。回退遺留設定那行用 `[when-status:…=superseded][by:2027-12-31]`,`when-gone` 不能用，因為現在常數還不存在，推送時會被判成條件已成立而擋下。
- **修正關卡是單一平台出口的例外:** 照程式查，修正關卡會把「有平台沒設 run_cmd」記成那一項沒過，已照實寫進〈回退〉。
- **巢狀類別的修法:** 改在本篇判定表裡先換綁定名，不改借來的 `_choice_cs_bound_hit`;`外層.內層.方法` 的篩選本身修不到，寫進〈實務隱患〉。
- **「第二個使用者」那句補在哪:** 選擇點那批的 C# 說明，開檔查到在 `Systems/guard-kill`(`Systems/csharp規則包` 的跑法欄指過去)，所以補在 `Systems/guard-kill`;也點名了同一行「合約測試閘逐字不變」要改。
- **規格與席報告的衝突:** 沒有發現。

真的開的臨時目錄：沒有。我在自己的 scratchpad 存過兩個暫存檔，已用字面路徑刪掉。

檔案:
- /Users/enzo/harness/lumos-csharp-l3/docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md
