---
type: project
status: doing
created: 2026-12-05
updated: 2026-12-05
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/規格閘
  - Systems/guard-kill
  - Systems/kotlin規則包
related:
  - "[[Issues/choice-layer給結果檔又帶part時不記帳也不說]]"
  - "[[Issues/壞版測試逾時被報成測試掛住加Gradle輸出]]"
  - "[[Issues/choice-kill存活一律說沒有測試守著]]"
  - "[[Issues/比較運算的選擇點常抽不到邊界互換]]"
  - "[[Projects/選擇點挑法易混淆寫法優先_計劃]]"
  - "[[Projects/選擇點存活回指條款_計劃]]"
  - "[[Projects/一行多決定漏查量測_計劃]]"
---
# 選擇點變異回報修補_計劃

## 白話

推送前那道選擇點檢查(`lumos choice-kill`)把改到的一行換成一個「壞法」,跑守著它的測試:紅了叫殺掉、全綠叫存活。2026-12-03 新 Android 小專案全流程實驗記下四個毛病,都是「工具知道的事沒說出來,或說錯了」:

1. **記判讀時多帶 `--part` 就整個沒記。** `lumos choice-layer <結果.json> --list <編號> --part 1` 只印材料、rc 0,結果檔一眼都沒看。
2. **壞版測試逾時被說成像編譯問題。** 訊息只有「測試掛住」加一段 Gradle 結尾輸出(`compileDebug UP-TO-DATE …`),看不出是逾時、上限幾秒。
3. **存活一律說「沒有測試守著」。** 明明跑了 22 支守的測試都沒抓到,讀的人以為要補一支新測試,其實是現有測試抓不到這個壞法。
4. **比較運算常抽不到邊界互換。** `if (daySum > CAP)` 抽到 `if (true)` 被殺就算處置完,`>` 換 `>=` 的漏洞到代碼審第 2 輪才被人手抓到。

比喻:前三件是儀表板的字寫錯了(引擎沒壞);第四件是抽查員抽籤時,最容易藏問題的那張籤常常抽不到。

## 根因(以程式碼為準,2026-12-05 讀 4918a8182)

1. `cmd_choice_layer` 依序判 `withdraw`、`part`、`template`、`result`,先命中的模式直接 return,後面給的選項不看也不擋。同族:`--withdraw` 帶結果檔、`--template` 帶結果檔、結果檔帶 `--redo`、`--reason` 沒配 `--withdraw`,都一樣被靜默忽略。只有 `--template` 與 `--part` 同給是文件寫明可以的(`--part` 優先;[[Projects/選擇點存活回指條款_計劃]] 範圍 8 寫「不必再帶 --template」)。
2. `cmd_guard_kill` 壞法那次逾時(上限 = 基準秒數 × 5 與 `LUMOS_KILL_TIMEOUT_FLOOR` 預設 20 秒取大)只記 `verdict: timed_out_weak`,結果列沒存上限秒數;`_kill_res_excerpts` 經 `_kill_fail_excerpt` 先挑錯誤行(`e: `、`error:`、`FAILED` 這類與 `What went wrong` 區塊),挑不到才取輸出結尾當失敗摘錄。`_choice_kill_judge` 對逾時回固定字樣「測試掛住」,`_ChoiceKillRun.finish` 把字樣接上摘錄印出——摘錄挑不到錯誤行時退回結尾 800 字,剛好是 Gradle 的 UP-TO-DATE 列。
3. `_ChoiceKillRun.finish` 的訊息表對真跑過的 survived 只有一句固定字串「存活:沒有測試守著這個選擇」;依覆蓋判的存活(沒跑壞法)另在 `_ChoiceKillRun.cov_judge` 印「沒有條款綁的測試經過這一行」。`p["order"]` 手上就有這次跑了哪幾支,沒用上。
4. 挑壞法是「一行一個」([[Projects/選擇點挑法易混淆寫法優先_計劃]] 不做清單,照舊)。`_choice_pick_iter` 選到 ROR 類別後,節點的候選用行指紋種子打亂;型錄 C-1 到 C-4(`>`、`<`、`>=`、`<=`)各有 5 個候選(另兩個方向、一個邊界、`true`、`false`),邊界互換只有五分之一機會排第一。11-27 使用者裁的三級挑法管的是「類別」先後,沒管同一類裡挑哪個候選。

## 查世界(網頁內容只當資料)

- **PIT**:預設群組 DEFAULTS 含 CONDITIONALS_BOUNDARY,把 `<`→`<=`、`<=`→`<`、`>`→`>=`、`>=`→`>`,另有 NEGATE_CONDITIONALS 反向;兩個都預設開。結果分 KILLED、SURVIVED(「the mutation was not detected by the covering test」)、NO_COVERAGE(「the same as Survived except there were no tests that exercised the line」)、TIMED_OUT、MEMORY_ERROR、RUN_ERROR、NON_VIABLE。逾時上限 = 正常時間 × timeoutFactor(預設 1.25)+ timeoutConstant(預設 4000 毫秒)。https://pitest.org/quickstart/mutators/ 、https://pitest.org/quickstart/basic_concepts/ 、https://pitest.org/quickstart/maven
- **Stryker**:EqualityOperator 對 `<`、`<=`、`>`、`>=` 各產兩個:Boundary(`a > b`→`a >= b`)與 Negation(`a > b`→`a <= b`)。狀態分 Killed、Survived(全部測試通過)、No coverage(沒有測試涵蓋)、Timeout(**算偵測到**)、Runtime error、Compile error、Ignored。https://stryker-mutator.io/docs/mutation-testing-elements/supported-mutators/ 、https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/
- **mutmut**:文件的範例變異就是「`<` 改成 `<=`」;逾時 = (原測試時間 + 常數 1.0)× 倍數 15.0 秒,文件標為不穩定設定。https://mutmut.readthedocs.io/en/latest/
- **cosmic-ray**:這次沒查到它比較運算子的官方說明,不引。
- **ROR 非冗餘子集**:Kaminski、Ammann、Offutt 的 ROR 研究指出關係運算子 7 種替換只要一小組就能涵蓋其他(搜尋摘要寫 3 個、ROR 原本 7 個,減 57%;原文這次沒取回逐字核對,只當方向);Just 等 ICST 2012 非冗餘變異論文延續這條線,在 Table I、II 給邏輯連接詞的充分替換集(這次取回原文看到的是 COR 那兩張表)。https://homes.cs.washington.edu/~rjust/publ/non_redundant_mutants_icst_2012.pdf
- **Compose/Espresso 等閒置**:Android 官方參考寫 `ComposeNotIdleException`「Thrown in cases where Compose can't get idle in Espresso's defined time limit」;Espresso 的上限由 `IdlingPolicies.setMasterPolicyTimeout`、`setIdlingResourceTimeout` 調。預設秒數官方參考頁沒寫,社群文章有寫 60 秒也有寫 26 秒,這份不寫死秒數。https://developer.android.com/reference/kotlin/androidx/compose/ui/test/junit4/android/package-summary 、https://developer.android.com/reference/androidx/test/espresso/IdlingPolicies

## 實測(來源)

- 實驗專案(lumos-android-lab)批 4a 範圍 `4f170b2..ff9c96a`:有壞法的行 255([[Verification/2026-11-28_選擇點挑法三級實驗專案重算]]);同範圍新增的正式程式碼行 1607 行裡,含 `<`、`>`、`<=`、`>=` 比較的約 17 行(2026-12-05 用一次性正規式數 `git diff -U0`,去掉泛型與 `->`;是估計值,不是 ast-grep 命中數),約佔有壞法行數的 7%。
- 實驗專案批 4b 單份 choice-kill 一個壞法約 40 秒、整批 99 個壞法 4574 秒(約 46 秒一個)([[Verification/2026-12-03_選擇點平行前置量測]])。
- 一行多挑別的類別:五批 1039 行有壞法、多跑 323 個,藏起來的行 2.8%,低於 3% 門檻,照舊不做([[Verification/2026-12-02_一行多決定第二段量測]]);那次每類只取第一個候選,同一類裡的其他候選沒量——第 4 件正是這個空白。

## 用詞

- **模式**:`choice-layer` 的四種用法——撤回(`--withdraw`)、取份(`--part`)、出材料(`--template`)、記判讀(結果檔)。
- **逾時上限**:`cmd_guard_kill` 對壞法那一次給的秒數,`max(基準秒數 × 5, LUMOS_KILL_TIMEOUT_FLOOR)`;沿用,不改算法。
- **優先候選**:規則包 `check.py` 新常數 `CHOICE_FIRST_CAND = {"C-1": "$A >= $B", "C-2": "$A <= $B", "C-3": "$A > $B", "C-4": "$A < $B"}`(列號 → 那一列候選裡的某一個樣板);挑到這一列的節點時,這個候選排第一,其餘候選照舊用行指紋打亂接在後面。對照 PIT CONDITIONALS_BOUNDARY 的四個對映。

## 做法

1. **choice-layer 模式互斥(第 1 篇,同族一起修)**:`cmd_choice_layer` 開頭先算這次給了哪些模式與選項,用一張表判「這個模式讀不讀這個選項」,不讀的一律 rc 2、印「擋下:<模式>不用 <選項>」並說該怎麼下;只有 `--template` 加 `--part` 照現在走取份。主模式照現行先後(撤回、取份、出材料、記判讀)取排最前的那個,其餘模式的開關(結果檔、`--template`、`--withdraw`、`--part`)都當成「主模式不讀的選項」點名。表:
   - 記判讀(結果檔):讀 `--list`;不讀 `--part`、`--template`、`--withdraw`、`--redo`、`--reason`、`--diff`、`--branch`。
   - 取份(`--part`):讀 `--list`、可帶 `--template`;不讀結果檔、`--withdraw`、`--redo`、`--reason`、`--diff`、`--branch`。
   - 出材料(`--template`):讀 `--diff`、`--branch`、`--redo`;不讀結果檔、`--withdraw`、`--reason`、`--list`。
   - 撤回(`--withdraw`):讀 `--reason`、`--diff`、`--branch`;不讀結果檔、`--part`、`--template`、`--list`、`--redo`。
   給結果檔又帶 `--part` 的那句要明講「`--part` 是印材料用;記判讀把 `--part` 拿掉重下」。
2. **逾時講秒數(第 2 篇)**:`cmd_guard_kill` 判 `timed_out_weak` 時,結果列多兩欄 `timeout_s`(逾時上限無條件進位成整數秒)與 `gradle`(這一組 run_cmd 經既有的 `_gradle_task_list` 拆段後至少有一段是 Gradle,`cd app && ./gradlew test` 這類也算);`detail` 前面接「逾時:壞版測試跑超過時限 N 秒」。這兩欄要進三處白名單:`_KillHooks.flush` 交給 `on_row` 的列(連同 `cmd_guard_kill` docstring 的 on_row 欄位清單)、`result_out["rows"]`、kill-log 列。`_choice_kill_judge` 回傳多一個元素:判成逾時的那一列(其他情形 None),唯一呼叫端 `finish` 從它讀 `timeout_s` 與 `gradle`。帳上 reason 的冒號前段(治理帳統計「跑不出結果原因」用它當鍵)固定成「壞版測試跑超過時限」,秒數放冒號後:「壞版測試跑超過時限:上限 N 秒:<摘錄>」,統計不會因秒數不同拆成多個鍵;舊帳的「測試掛住」照舊統計成另一個鍵,不改舊帳。列沒帶 `timeout_s` 時(例如測試餵的假列)印不帶秒數的「壞版測試跑超過時限」;`finish` 對逾時在摘錄前加「最後輸出:」讓人不把它當原因;`gradle` 為真時同一行下面多印一行提示「Android 的 Compose 與 Espresso 測試在畫面不閒置時會等到 Espresso 的閒置上限才丟錯,可在測試 @Before 用 IdlingPolicies.setMasterPolicyTimeout 縮短,或調大 LUMOS_KILL_TIMEOUT_FLOOR」。逾時仍是弱證據、不算殺掉(見〈不做〉)。
3. **存活分清楚(第 3 篇)**:`finish` 對真跑過的 survived 印「存活:跑了 N 支守的測試都沒抓到這個壞法」,N 是這個壞法真的跑完的測試數(`p["order"]` 扣掉基準不綠拿掉的;開覆蓋時 `p["order"]` 已縮成經過那一行的守的測試,N 就是那個子集);依覆蓋判的存活那句照舊。兩句字面不同,一眼分得出「有測試經過但抓不到」(PIT 的 SURVIVED)與「沒有測試經過」(PIT 的 NO_COVERAGE)。帳上的 verdict 不變,只改印出的字。
4. **比較運算邊界互換優先(第 4 篇)**:規則包 `configs/ast-grep/kotlin-android/check.py` 加 `CHOICE_FIRST_CAND`(見〈用詞〉),`choice_tables` 交出的表多一鍵 `first`;自檢(同 `CHOICE_TIERS` 的慣例,有問題整張表判壞):鍵要是表裡的列號、值要是那一列候選之一。`_choice_pick_iter` 與包它的 `_choice_pick` 各多一個具名參數 `first=None`(建 `functools.partial(_choice_pick, …, tiers=…)` 那處一起帶 `first=tables.get("first")`);自檢要看解析後的列,所以放在讀完列之後,不像 `_choice_tier_problems` 只看常數本身。`_choice_pick_iter`:這一列有優先候選時,它排第一、其餘照舊打亂;`first` 是 None 或空字典時挑法跟改之前逐項相同。類別先後(三級)不動,所以只有「挑到 ROR 那一類」的行受影響。
   - **壞法數增加:0**。仍是一行一個壞法,只換同一行挑哪個候選;`--max-mutants` 預設 30、`--max-seconds` 預設 1800 都不用改。耗時可能上升:殺掉的壞法在第一支紅燈就停,存活要跑完所有守的測試,邊界候選比 `true` 難殺,存活變多時每個壞法平均秒數會變長(下面 40 到 46 秒是以殺掉為主的批次量到的)。
   - **一次性成本**:殺掉與放行過的行照既有有效處置決策不重跑(鍵不帶壞法);帳上「依測試雜湊判的存活」而這次挑到的壞法換了的行,照三級挑法計劃 S9 判成沒紀錄、重跑一次;依覆蓋判的存活(`via: cov`)雖然不比壞法,但覆蓋指紋 `_choice_cov_sha` 含壞法的 `new_sha`,壞法換了指紋就對不上,同樣排進重跑。以批 4a 估:含比較的行約 7%,其中挑到 ROR 那一類、原本又不是邊界候選的才會換(約五分之四),上限約 13 行;實驗專案帳上那範圍的存活 21 行全部放行過,所以實際重跑 0 行。新專案每次推送的壞法數不變,時間見上一條。
   - **另一個做法給人裁(這份不做)**:比較運算的行「固定多試一次邊界互換」(像 PIT 與 Stryker 都產邊界與反向兩個)。照上面的估計,有壞法的行多約 7% 的壞法:批 4a 多約 17 個、以一個 40 到 46 秒算多 11 到 13 分鐘;五批 1039 行同比例約多 70 個、約 50 分鐘;一次預設上限 30 個壞法,會更常印「還有 N 個沒跑,再跑一次」。它也要動「一行一個壞法」的資料形狀(有效處置以行為鍵),所以單獨開計劃。
   - 型錄〈選擇點表〉說明段補一句「C-1 到 C-4 挑到時邊界互換排第一,常數在 check.py 的 CHOICE_FIRST_CAND」。

## 落點

- [[Systems/規格閘]]:choice-layer 模式互斥那條 WHY;choice-kill 訊息(逾時秒數、存活分兩句)的 WHY;挑壞法 WHY 補「ROR 比較四列邊界互換排第一」。
- [[Systems/guard-kill]]:逾時列多 `timeout_s`、`gradle` 兩欄與 detail 字樣。
- [[Systems/kotlin規則包]]:`CHOICE_FIRST_CAND` 與自檢。
- 型錄 `skills/kotlin-idioms/checks-catalog.md` 的家是 [[Systems/kotlin規則包]],說明段補一句。
- 四篇 Issue 修好後改 done,指到本計劃;第 4 篇記下人裁的另一個做法與成本。

## 不做

- 不把逾時算殺掉:PIT 與 Stryker 把逾時算偵測到,這裡照 [[Systems/guard-kill]] 的 KEY 仍是弱證據(整條命令逾時可能是環境,不是壞法造成;[[Projects/選擇點變異加速第四段_計劃]] 也否決過「逾時直接判殺掉」,因為只知道有測試掛住、不知道哪一支守著規格),只補訊息。
- 不改逾時上限算法(5 倍與 20 秒下限),也不自動改專案的 Espresso 閒置上限,只印提示。
- 不做「比較運算固定多試一次」:要人裁,成本見〈做法〉4。
- 不改「一行只挑一個壞法」,也不改三級類別先後(11-27 使用者裁)。
- 不擴大存活提示的建議邊界值(現在只在一邊是整數字面值時算);右邊是常數名的情形另議。
- 不讓已殺掉或已放行的舊行改挑(照有效處置決策)。

## 驗收條款

- [S1] 當 `lumos choice-layer <結果.json> --list <編號> --part 1` 時,應 rc 2、標準錯誤印「--part 是印材料用」、治理帳不多任何一筆、標準輸出不印材料 [test:t_choice_layer_mode_conflict]
- [S2] 當 choice-layer 同時給兩種模式(結果檔加 `--template`、結果檔加 `--withdraw`、`--withdraw` 加 `--part`)或給了該模式不讀的選項(結果檔加 `--redo`、`--template` 加 `--reason`)時,應 每種都 rc 2、訊息點名那個選項、治理帳不多任何一筆;`--template --part 2 --list <編號>` 應 照現在印第 2 份 [test:t_choice_layer_mode_conflict]
- [S3] 當壞法那一次逾時時,cmd_guard_kill 的結果列 應 帶 `timeout_s` 等於逾時上限無條件進位的整數秒、detail 以「逾時:壞版測試跑超過時限 N 秒」開頭 [test:t_guard_kill_timeout_detail_secs]
- [S4] 當 choice-kill 的壞法逾時時,那一行 應 印「跑不出結果:壞版測試跑超過時限:上限 N 秒」、N 等於逾時上限,摘錄前 應 有「最後輸出:」,帳上 reason 應 以「壞版測試跑超過時限:上限 N 秒」開頭、冒號前段是「壞版測試跑超過時限」;結果列沒有 `timeout_s` 時 應 印不帶秒數的「壞版測試跑超過時限」 [test:t_choice_kill_timeout_reason_secs]
- [S5] 當逾時那一組的 run_cmd 是 Gradle 時,choice-kill 應 多印一行提到 IdlingPolicies 與 LUMOS_KILL_TIMEOUT_FLOOR 的提示;run_cmd 不是 Gradle 時 應 不印 [test:t_choice_kill_timeout_gradle_hint]
- [S6] 當一個壞法跑了 3 支守的測試(其中 1 支基準不綠拿掉)都綠時,choice-kill 應 印「存活:跑了 2 支守的測試都沒抓到這個壞法」且整個輸出不含「沒有測試守著」;依覆蓋判的存活 應 照舊印「沒有條款綁的測試經過這一行」 [test:t_choice_kill_survived_ran_n_tests]
- [S7] 當一行只有 C-1 節點(`if (daySum > CAP)`)時,挑壞法 應 換十個不同行指紋都挑到 `daySum >= CAP`;C-2、C-3、C-4 應 分別挑到 `<=`、`>`、`<`;換下一個候選時 應 交出其餘四個候選各一次 [test:t_choice_pick_ror_boundary_first]
- [S8] 當 `first` 不傳或傳空字典時,挑壞法 應 跟改之前寫死的期望值同一個壞法;傳一份不含 C-1 的 `first` 時 C-1 行 應 跟不傳一樣照舊打亂 [test:t_choice_pick_ror_boundary_first]
- [S9] 讀選擇點表 應 在 CHOICE_FIRST_CAND 的鍵不是表裡的列號、或值不在那一列候選裡時回報問題、整張表判壞 [test:t_choice_tables_first_cand_problems]
- [S10] 推送前挑選要跑的壞法 應 讓 C-1 行帳上是殺掉或放行的照舊不重跑,帳上是依測試雜湊判的存活而新挑到邊界候選的行判成沒紀錄、排進重跑 [test:t_choice_pick_boundary_first_keeps_disposed]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 合法結果檔加 `--list <編號> --part 1` | rc 2;stderr 含「--part 是印材料用」;帳行數不變;stdout 空 | Issue 1〈什麼條件算修好〉二選一取 rc 2;AI 自定(2026-12-05):照記會讓人以為 `--part` 有作用 |
| S2 | 結果檔加 `--template`;結果檔加 `--withdraw a.kt:3`;`--withdraw a.kt:3 --part 1 --list X`;結果檔加 `--redo a.kt:3`;`--template --reason 理由` | 五種都 rc 2、訊息點名多出的選項、帳不變 | 全域規則「同族一次掃完」;AI 自定(2026-12-05) |
| S2 | `--template --part 2 --list <編號>` | rc 0、印第 2 份 | [[Projects/選擇點存活回指條款_計劃]] 範圍 8「不必再帶 --template」 |
| S3 | 假測試命令:被改的檔含壞法字樣時才 `sleep 30`、否則立刻成功(基準約 0.1 秒);`LUMOS_KILL_TIMEOUT_FLOOR=2` | verdict timed_out_weak、timeout_s 2、detail 以「逾時:壞版測試跑超過時限 2 秒」開頭 | Issue 2;上限算法沿用 5 倍與下限取大 |
| S4 | S3 那一列交給 choice-kill 判 | 「跑不出結果:壞版測試跑超過時限:上限 2 秒」;摘錄前「最後輸出:」;帳上 reason 以「壞版測試跑超過時限:上限 2 秒」開頭 | Issue 2 |
| S4 | 同上但列裡拿掉 timeout_s | 「壞版測試跑超過時限」不帶秒數 | 舊帳相容;AI 自定(2026-12-05) |
| S5 | run_cmd `./gradlew test`(另一案 `cd app && ./gradlew test`)、逾時 | 多一行含「IdlingPolicies」與「LUMOS_KILL_TIMEOUT_FLOOR」 | Issue 2;Android 官方 ComposeNotIdleException 說明 |
| S5 | run_cmd `python3 -m pytest`、逾時 | 沒有那一行 | AI 自定(2026-12-05) |
| S6 | 守的測試 3 支,1 支基準 abort、2 支 survived | 「存活:跑了 2 支守的測試都沒抓到這個壞法」;不含「沒有測試守著」 | Issue 3;PIT SURVIVED 與 NO_COVERAGE 的區分 |
| S7 | `if (daySum > CAP)`,行指紋十個不同值 | 十次都是 `daySum >= CAP` | Issue 4 實例;PIT CONDITIONALS_BOUNDARY |
| S7 | `a < b`、`a >= b`、`a <= b` | 分別 `a <= b`、`a > b`、`a < b` | PIT CONDITIONALS_BOUNDARY 對映表 |
| S8 | S7 那行不傳 first;同一行傳只含 C-2 的 first | 兩者都等於改之前寫死的期望值 | AI 自定(2026-12-05):沒表就是舊挑法 |
| S9 | 表裡加 `"C-99": "$A >= $B"`;把 C-1 的值改成 `$A == $B` | 兩次都回報問題、整張表判壞 | 同 CHOICE_TIERS 自檢慣例 |
| S10 | 帳上三行 C-1:殺掉且測試仍綁、放行、依測試雜湊判的存活(帳上壞法是 `true`) | 前兩行不重跑;第三行判沒紀錄、重跑的是 `>=` 壞法 | [[Projects/選擇點挑法易混淆寫法優先_計劃]] S9 與有效處置 WHY |

## 回退

一次 git revert 功能提交即可:choice-layer 回到先命中先走、訊息回到原字樣、`CHOICE_FIRST_CAND` 與自檢拿掉、`_choice_pick_iter` 的 `first` 參數拿掉。逾時列多出的 `timeout_s`、`gradle` 回退後沒人讀、不影響舊讀法;存活與逾時的 verdict 從沒改過。帳上逾時的 reason 字樣會變(上線期間寫「壞版測試跑超過時限:…」,回退後新寫的回到「測試掛住:…」),統計會分成兩個鍵各自計數,不改舊帳。回退後,上線期間因換到邊界候選而重跑過的存活行,會因壞法又換回去再判沒紀錄一次(多跑、不漏判)。

## 實務隱患

- 模式互斥會擋掉原本「多帶了也沒事」的下法;有人的腳本或派工詞裡習慣多帶 `--diff` 給記判讀,上線後會被擋,訊息要直接給正確的下法。
- `timeout_s` 是上限不是實際花的秒數(逾時那次被收掉,實際就是上限附近);訊息寫「超過時限 N 秒」,不寫「跑了 N 秒」。
- 邊界互換優先後,第 3 級 ROR 行的存活可能變多(邊界比 `true`、`false` 難殺);這是目的,但判讀量會上升。
- 規則包與 lumos 版本錯位時(規則包舊、沒有 `first`),靜默退回舊挑法;跟三級挑法同一個 REVISIT 處理,不另開。
- 併發:工具鏈本 repo 不審多個會談同時寫同一本帳;平行 choice-kill 的每一份子程序各自挑壞法,優先候選是固定常數、不靠亂數,同一行在每一份挑到的一樣。
- 效能:挑壞法只多一次查表與把一個候選移到最前面,不進測試熱路徑;逾時列多兩個短欄位,帳的大小不明顯變。
- 資源:不新增子程序、檔案或鎖;逾時那次的子程序收法照 `cmd_guard_kill` 現行做法不動。
- 守衛面(誤擋的逃生口):模式互斥擋下時訊息直接給正確下法,把多帶的選項拿掉重下即可,不另設略過旗標;邊界候選讓存活變多時,照現行存活處置(補測試或放行)走,放行照舊留帳。

REVISIT:2027-02-28 看邊界互換優先上線後各專案 C-1 到 C-4 行的存活被放行成「等價」的比例;超過一半就重新檢討優先候選。

已排除:金流:只改本機選擇點檢查的訊息與候選順序,不碰付款
已排除:對外送出:都在本機跑,不發任何對外請求
已排除:不可逆:帳上只多欄位不改舊列,git revert 即回到原行為

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 模式互斥 | 同族一次掃完;靜默忽略選項是 Issue 1 的根因 | [[Issues/choice-layer給結果檔又帶part時不記帳也不說]] |
| 逾時講秒數、不改算法 | PIT 用 1.25 倍加 4 秒、mutmut 用(時間 + 1)× 15;各家都把上限當設定值公開 | https://pitest.org/quickstart/maven 、https://mutmut.readthedocs.io/en/latest/ |
| 逾時仍算弱證據 | PIT 有獨立的 TIMED_OUT、Stryker 把 Timeout 算偵測到;我們照 guard-kill 既有決定 | https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/ 、[[Systems/guard-kill]] |
| Gradle 提示 | ComposeNotIdleException 由 Espresso 的時間上限決定,可用 IdlingPolicies 調 | https://developer.android.com/reference/kotlin/androidx/compose/ui/test/junit4/android/package-summary 、https://developer.android.com/reference/androidx/test/espresso/IdlingPolicies |
| 存活分兩句 | PIT SURVIVED 與 NO_COVERAGE 分開;Stryker Survived 與 No coverage 分開 | https://pitest.org/quickstart/basic_concepts/ |
| 邊界互換優先 | PIT DEFAULTS 含 CONDITIONALS_BOUNDARY;Stryker 每個比較都產 Boundary;ROR 非冗餘子集研究 | https://pitest.org/quickstart/mutators/ 、https://stryker-mutator.io/docs/mutation-testing-elements/supported-mutators/ 、https://homes.cs.washington.edu/~rjust/publ/non_redundant_mutants_icst_2012.pdf |

PRIOR-ART:模式互斥照 argparse 的互斥群組概念,但混合「可同給」的 `--template --part`,改用自己的一張表;不用 argparse 的 add_mutually_exclusive_group(它不認結果檔這個位置參數與選項的組合)。
RETIRE-IF:choice-layer 拆成子指令(每個模式自己的 parser)時,互斥表整張拿掉。
PRIOR-ART:逾時訊息照 PIT TIMED_OUT 與 mutmut 公開上限的做法,把上限秒數講出來;Android 提示照官方 ComposeNotIdleException 與 IdlingPolicies 說明。
RETIRE-IF:連續兩個月實驗與消費專案的逾時裡沒有一筆是 Gradle 專案,拿掉 Android 那行提示;逾時改算殺掉時(另案)整段改寫。
PRIOR-ART:存活分兩句照 PIT 的 SURVIVED 與 NO_COVERAGE、Stryker 的 Survived 與 No coverage。
RETIRE-IF:存活訊息改成直接列出跑過的測試名清單時,這句計數拿掉。
PRIOR-ART:邊界互換優先照 PIT CONDITIONALS_BOUNDARY 的四個對映與 Stryker 的 Boundary 變異;我們一行一個,所以取「排第一」而不是「多產一個」。
RETIRE-IF:人裁改成比較運算固定多試一次邊界互換時,優先候選表拿掉;或上線三個月 C-1 到 C-4 行挑到的邊界壞法被判等價放行超過一半。

- 改 `scripts/test_lumos.py` 要先由使用者核可 `lumos anchor approve`(測試總檔有錨點);既有釘值測試若有 C-1 到 C-4 行的壞法內容被釘,實作時用 `-k choice` 找出來一起改;釘著「測試掛住」字樣的既有測試(choice-kill 逾時 reason、合併版跑不出結果原因、治理帳「跑不出結果原因前 5」統計那幾支)也一起改成新字樣。
