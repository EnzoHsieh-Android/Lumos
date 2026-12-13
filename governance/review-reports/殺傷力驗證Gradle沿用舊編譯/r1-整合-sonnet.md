severity: major

# 設計審(整合與知識同步席):殺傷力驗證Gradle沿用舊編譯_計劃

已逐節讀完全文。對照的是 `/Users/enzo/harness/lumos-toolchain-gradle-nowatch` 的 `scripts/lumos`、`scripts/test_lumos.py` 與圖譜。我沒有實跑 Gradle,第 1 條的行為推論來自 spec 自己對 UP-TO-DATE 的定義和程式流程。

## Finding 1:第二層會把「壞法剛被編過」的合法重跑判成沿用舊編譯

severity: major
blocking: 是——照 spec 實作,選擇點最常走的「快篩後逐支重跑」路徑上,真殺掉和真存活都會被降成「跑不出結果」,實作者會做出壞系統。

- spec 段落:〈做法〉第二層與「接上逐支流程」「接上合併快篩」,〈依據來源〉第 5 列。
- 引句:「輸出任何一行(去掉行尾空白)完全等於 `> Task <模組路徑>:compile<變體><語言> UP-TO-DATE`」
- 引句:「快篩只是加速,逐支那邊已有第一層,重跑多半得到真結果」
- 問題:spec 把「壞法那次的編譯任務是 UP-TO-DATE」一律當成沿用舊編譯。Gradle 的 UP-TO-DATE 只比對「上一次執行」的輸入輸出。工具每套一次壞法、跑完還原,中間不再跑建置。所以同一個壞法被連續編兩次時,第二次的 UP-TO-DATE 是合法的,因為上一次建出的就是同一份壞法。
- 具體情境(程式對照):
  - 合併快篩跑完會還原(`_kill_merge_screen`:`_kill_run(mcmd…)` 後接 `_kill_merge_restore`)。
  - 快篩結果不是 pass,也就是「有失敗」「沒跑乾淨」或「編不過」時回 `"single"`。
  - 逐支流程接著對同一個壞法重新套用同一份內容,再跑 `cmd`。compile 任務這時必然是 UP-TO-DATE。
  - 逐支迴圈裡,基準已快取(`if cmd not in baselines`)時,同一壞法綁定多支測試也一樣:第 2 支以後的壞法那次,compile 都是 UP-TO-DATE。
- 後果:
  - 判定函式 `_choice_kill_judge` 把帶弱證據的存活判成 `no_result`。
  - 帶弱證據的殺掉在 `_KillHooks.flush` 變 `killed_weak`,不算決定性。
  - 快篩紅了才落到逐支的真殺掉,全部被降級。多支測試都綠的真存活也變 `no_result`。
  - 合併快篩那條也一樣:`pass` 後若與前一次建出的壞法同內容,會被改成 `unclean`。這會餵斷路器,斷路器跳開後整個平台改逐支,更慢。
- spec 的 S5、S6 預期值只測「判讀回真時要標弱」,沒有任何「壞法剛被編過所以合法」的反例條款。
- 佐證:
  - file: `scripts/lumos:30849`(`if cmd not in baselines`,基準只在第一次看到該指令時重跑)。
  - file: `scripts/lumos:30920-30935`(每條配方 `_kill_revert` 後不再有建置)。
  - file: `scripts/lumos:32956-32975`(快篩跑完立刻還原再回 `"single"`)。
  - file: `scripts/lumos:91694`(弱存活判 `no_result`)。
  - file: `scripts/lumos:31096-31103`(弱殺掉不停組)。
- 要補的條款:判讀要排除「同一份壞法內容上一次呼叫已經編過」的情形,例如記上一次成功執行壞法時的內容雜湊。

## Finding 2:第一層加在共用函式,對合約測試閘等其他呼叫者的影響沒有逐一評估

severity: minor
blocking: 否——行為差異是耗時與共用背景程序的副作用,不改判定,實作者不會因此做錯功能。⚠ 我沒實跑 Gradle 驗證下面的守護程序行為。

- spec 段落:〈做法〉第一層、〈不做〉第 3 條、〈實務隱患〉。
- 引句:「這個變數也會傳給不是 Gradle 的指令(Python、npm、dotnet),它們不讀,行為不變。」
- 問題:呼叫 `_kill_run` 的地方共有九處:
  - `scripts/lumos:30849`:guard kill 的基準。
  - `scripts/lumos:30912`:guard kill 的壞法那次。
  - `scripts/lumos:31606`:合批編譯。
  - `scripts/lumos:32487`、`32812`:覆蓋基準。
  - `scripts/lumos:32755`、`32958`:快篩。
  - `scripts/lumos:51146`:程式檢查(`_lint_project_run_one`)。
  - `scripts/lumos:85590`:冒煙探針。
  - `scripts/lumos:85848`:合約測試閘。
- 其中合約測試閘、冒煙探針、程式檢查跑在使用者真正的工作樹,不是隔離工作樹,共用使用者平常的 Gradle 背景程序。
- 影響:
  - 這些呼叫者跑的是未被改動的程式碼,根本不會有「沿用舊編譯」的誤判。關監看對它們只有成本:每次多一次掃檔、使用者的 IDE 或開發建置下一次冷啟動。
  - 合約測試閘單支超時預設 180 秒、整套 600 秒,而且 `bound_tests.parallel` 可同時開多個。〈實務隱患〉只講「選擇點一行跑多支測試會累加」,沒評估閘的耗時與逾時邊際。
  - spec 把「合約測試閘、程式檢查」列為受益者,實際上它們只受影響、不受益。
- 佐證:`docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:124`(real 逐支用 `_kill_run`,超時預設 180 秒、整套 600 秒);Gradle daemon 共用只是 spec 自己「沿用同一個背景程序」的說法,未驗。

## Finding 3:舊計劃的範圍與 PRIOR-ART 明文反對改共用環境,新計劃沒承接也沒列入要同步的筆記

severity: minor
blocking: 否——不影響實作正確性,但三個月後的讀者會看到兩篇互相矛盾的決策且沒有翻案紀錄。

- spec 段落:front matter 的 `lands_in`(只有 `Systems/guard-kill`)、〈依據來源〉第 2 列、〈不做〉。
- 引句:「吃到舊編譯結果在殺傷力、選擇點、合約測試閘、程式檢查都會誤判,一條規則全部蓋到」
- 與 `Projects/殺傷力驗證編譯快取誤判_計劃` 的衝突:
  - 該計劃〈範圍〉寫「不改合約測試閘與其他呼叫 `_kill_run` 的地方」。
  - 它的 PRIOR-ART 第③點寫「甲……而且 `_kill_run` 還有其他 3 處呼叫……改它的環境會波及」,所以選了丙。新計劃等於翻回甲的形狀,卻沒有寫「為什麼這次可以改環境」,也沒說那三處呼叫是否評估過。
- 另外三處漏列:
  - `Systems/guard-kill.md:95` 寫「一般的破壞測試指令與 Kotlin 平台除了兩處共用改動之外不變」,第一層上線後這句會變錯。
  - `Systems/bound-tests-gate.md` 與 `Systems/規格閘.md:160`(env 一律走 `_choice_shard_scrub_env`)描述了 `_kill_run` 的環境組法,都沒被點名要更新。
  - 新計劃 `related` 連了 `Projects/殺傷力驗證編譯快取誤判_計劃`,但沒說要回頭補一句「GRADLE_OPTS 這次已改,見本計劃」。
- 佐證:`docs/lumos-toolchain-knowledge/Projects/殺傷力驗證編譯快取誤判_計劃.md:33`、`:36`。
- 專案鐵則 5 要求改到的每支檔的家都要寫說明。`lands_in` 應至少加上 `Systems/bound-tests-gate`,並走 `lumos decision-add` 記翻案。

## Finding 4:第二層只接兩處,spec 的依據來源列卻聲稱涵蓋所有呼叫者

severity: minor
blocking: 否——缺口屬於覆蓋範圍,不是錯誤實作。

- spec 段落:〈做法〉「接上逐支流程」「接上合併快篩」、〈依據來源〉第 2 列。
- 問題:同樣會寫入壞法再跑 Gradle 的路徑還有:
  - 合批編譯 `apply_compile`(`scripts/lumos:31606`、`31727` 起):沿用舊編譯時會誤報「編得過」。
  - 覆蓋基準 `_kill_measure_singles`:`scripts/lumos:32487`、`32812`。
- 這兩處只有第一層,沒有第二層兜底。〈不做〉沒講、`RETIRE-IF` 也沒涵蓋。第 1 條補完整後,同一條規則是否要接這兩處也得一併回答。

## Finding 5:RETIRE-IF 與 REVISIT 要看的「原因欄」在殺傷力帳本裡不存在

severity: minor
blocking: 否——只影響三個月後能不能判斷要不要撤。

- spec 段落:RETIRE-IF 第三句、REVISIT。
- 引句:「連續 90 天治理帳的選擇點與殺傷力紀錄裡沒有一筆原因是「編譯已是最新」」
- 問題:
  - `_kill_log_rows` 寫殺傷力帳本時只帶 `weak`(布林),不帶 `weak_why`。
  - `src_tag == _CHOICE_KILL_GATE` 時,choice-kill 的判定根本不寫殺傷力帳本。
  - choice-kill 記進治理帳的只有 `no_result` 的 reason 字串,被降級的 `killed_weak` 那種並不記原因。
  - 所以這個撤除條件的「殺傷力紀錄」半邊測不出來,REVISIT 2027-03-13 時沒法機械數。
- 佐證:`scripts/lumos:31054-31077`;`scripts/lumos:91699`(弱證據理由只進 no_result 的 reason)。

## Finding 6:合併快篩改判 unclean 時,斷路器是否計數沒定義

severity: minor
blocking: 否——寫實作時查一下就能決定,不致做出不可修的錯。

- spec 段落:〈做法〉「接上合併快篩」。
- 引句:「斷路器照沒跑乾淨計數」
- 問題:
  - `_choice_merge_classify` 回的是三元組 `(類, 原因, 計不計斷路器)`。
  - spec 沒說被覆寫成 `unclean` 的這一筆,第三欄是 True 還是 False。
  - 第 1 條的誤判頻率一高,這個值會直接決定合併功能會不會被斷路器關掉。
- 佐證:`scripts/lumos:31346-31376`;`scripts/lumos:32990-32992`(`_kill_merge_breaker(mg, c.plat, kind, counts, why)`)。

## 其他逐項核對

- 交叉引用:`Projects/Android流程與搶票功能_調研`、`Projects/選擇點變異加速_計劃`、`Projects/殺傷力驗證編譯快取誤判_計劃`、`Systems/guard-kill` 都存在。Issue 節點在凍結提交裡,session 目錄沒有,不算錯。
- 引用的函式與旗標:`_gradle_task_list`、`_gradle_module_candidate`、`_under_root`、`_situation_rule_android_cmd_problem`、`_choice_kill_judge`、`_choice_merge_classify` 都存在。
- 簽名核對:`_gradle_module_candidate(proot, src_abs)` 與 spec 用法相符。
- 弱證據理由重複兩份:spec 說有兩處各寫一份,屬實。位置在 `scripts/lumos:30987` 與 `scripts/lumos:31096`。
- `--json` 濾除清單:spec 要加 `_build_stale`,屬實。位置在 `scripts/lumos:31013`,此處加上不影響 `t_guard_kill_json_purity`。
- 「`extra_env` 沒有 `GRADLE_OPTS`」:C# 呼叫端只帶 .NET 的環境變數,屬實。
- 既有測試會不會翻紅:
  - 測試總檔裡攔 `_kill_run` 的假函式(例如 `scripts/test_lumos.py:162904`、`163601`、`180398`)簽名都吃 `**kw`,不受新環境變數影響。
  - 我沒找到任何真跑 `_kill_run` 後比對完整環境的測試。
  - 新測試 S1 要假設「環境原本沒有 `GRADLE_OPTS`」,實作時要把測試機的值清掉,否則在設了該變數的 CI 或開發機上會誤紅。
- 治理帳欄位:`weak_why` 新字串會進 `no_result` 的 reason(格式 `survived(…)`),不影響 `merge_kind` 或統計鍵,只多一個字串變體。
- 圖譜固定席節點 `Systems/guard-kill` 的兩條合約:
  - `t_guard_kill_rc_precedence` 不影響:新增的弱證據只改 weak 標記,survived 仍回 rc 1。
  - `t_guard_kill_json_purity` 不影響:新欄位走旁路濾除、提醒只印 stderr。

## 實務隱患逐類

- 偽陽性與誤降級:見第 1 條。
- 耗時:見第 2 條。
- 資安、併發:無。只加固定字串到環境變數,不經 shell 拼接,不開新權限。
- 相容性:`-q`、改 `projectDir` 的專案、KMP 目標(例如 `compileKotlinJvm`,命名不是 `compile<變體>Kotlin` 形狀)判不出來。spec 只寫了前兩種,判讀會靜默回假。

最嚴重 severity:major;blocking 共 1 條(第 1 條)。
