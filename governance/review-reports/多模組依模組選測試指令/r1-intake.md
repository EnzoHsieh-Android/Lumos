# r1 收貨紀錄

preflight-4: ran

## 首輪前掃(2026-12-15,一個 sonnet 代理,固定四項)

- ① 未定義的詞:10 個(選擇點流程、規格閘、修正關卡、低風險推送的延後判斷、配方與壞法與基準、表態與背書、判定值、撞名檢查、人裁、治理帳、合批編譯檢查、守衛測試)。處置:〈名詞〉節各補一句。
- ② 壞引用:0。
- ③ 範圍自相矛盾:6 處,全部修進真檔:
  1. 〈不做〉說選擇點行為不變,但範圍 5 改 `cmd_guard_kill` 分組而選擇點也呼叫它 → 寫明帶選擇點來源標記的呼叫不重新分組,加一列預期值。
  2. 殺傷力訊息要列的模組資料夾在共用查法回傳裡拿不到(沒列在表裡的模組回 None)→ 回傳改四格,多帶「認出的模組資料夾」與「在不在表裡」。
  3. 範圍 3 只講合約測試閘,但 `_run_bound_tests` 還有規格閘、相依回歸、修正關卡三個入口 → 範圍 3、S3、S7 改寫成涵蓋全部入口。
  4. `_spec_gate_runnable` 只收 `platforms` 表、口徑是整批 → 寫明多收一個選填參數、整批口徑不變。
  5. 「認模組讀工作目錄」不涵蓋修正關卡(讀它展開的提交樹)→ 改寫成讀平台根所在的檔案系統。
  6. 低風險推送延後判斷的口徑寫錯(既有口徑是逐條「有 {method} 或沒設就留」)→ 改寫並加兩列預期值。
- ④ 機械宣稱驗語意(a 到 m 十三條):a、c、e、k 對;其餘部分對,修正如下(修改前 → 後):
  - b:「去掉結尾斜線與開頭的 ./」→ 加「頭尾空白」,並寫明另有 64 層上限、原說明是相對專案根。
  - d:「另有兩處靠平台數等於一」→「一處靠平台數等於一、三處走訪全部平台、一處查名字在不在」。
  - f:`_test_ref_method`「跟判測試存不存在同一套」→「跟合約測試閘判存在時相同的呼叫法」。
  - g:旁路只寫 `tails`、`reasons` → 加 `noresult`、`cs_ran`;`_no_run_cmd_reason` 要多收選填參數、兩個呼叫端。
  - h:探針不過「這支的綠被改判」→「整批改判成分不出、不算有跑過」(條款 S4 與預期值表同步)。
  - i:見 ③ 第 4、6 點。
  - j:`--json` 輸出是結果列去掉內部欄位後直接印 → 結果列的平台欄一律寫原平台名、另加 `module` 欄;判測試容易不穩時比的平台名改用原平台名。
  - l:對(舊版忽略不認得的鍵、帳本讀者只取固定欄);「用假帳本實跑舊版確認」留在回退節當實作時要做的事。
  - m:「lumos-cli-lifecycle 的決策」→「摘要裡的一行 WHY,是線索不是決策紀錄」。
- 沒有動到「核心裁定」的命中(兩條設計取捨——同名測試在合約測試閘全跑取最差、在殺傷力驗證不跑——前掃沒有異議)。

另:推送前規格閘指出 S7 標了維持既有行為不該進預期值表、S8 與 S9 沒有列 → S7 兩列移成表後的一段說明,S8、S9 各補列。

## r1 收貨(2026-12-15,七席全部交回後才落地)

席報告從各席逐字稿的最後一則回覆原樣存檔。機械三道:七份都已是正規化格式;引句除邊界席兩句外全數錨定;引用的程式位置都存在(回滾席一筆 missing 是不帶行號的裸檔名)。

編號:正確性 c1–c6、邊界 b1–b9、整合 i1–i8、資源併發 r1–r3、回滾 k1–k8、架構對齊 a1–a4、世界 w1–w5(各席報告裡的 F 序號照順序對應)。共 43 條,blocking 10 條(c1、c2、b1、b2、b3、i1、i2、i4、k1、k2)。

### 編排者重現表

| id | 怎麼重現 | 結果 |
|---|---|---|
| b1 | 引句太短錨不到。讀 `_run_bound_tests` 開頭:`load_platforms` 丟 `ValueError` 時回 `(None, "config platforms 壞…")`;讀 `_bound_tests_check`:結果是 None 時回狀態 no-config;印的那段對這個狀態只 `print("提醒:…")` | HIT 採信 |
| b4 | 引句不在快照。同一件事正確性席 c2 的兩句引句都錨定;讀 `cmd_guard_kill` 分組:鍵取 `r.get("platform") or platform_override or default_plat`,之後 `plats.get(plat)` | HIT 採信(與 c2 併) |
| b2 | 讀 `CODE_SKIP_DIRS`:只有 .git、node_modules、bin、obj、dist、build、__pycache__、publish、vendor、.vs、.idea;`_walk_test_files` 只略過這幾個 | HIT 採信 |
| i2、c5 | 讀 `cmd_guard_kill`:組的 `run_cmd` 為空時印擋下並 `return 2`,在分組迴圈裡;帳本寫在迴圈之後 | HIT 採信 |
| c1、k3、i3 | 讀 `_kill_log_rows`:寫帳是逐欄列出的字典,沒有展開結果列 | HIT 採信 |
| i1、b3、c3 | 讀 `_situation_rule_platform_for`:平台 `run_cmd` 為空直接拒絕;`_situation_rule_android_cmd_problem` 只讀平台 `run_cmd` | HIT 採信 |
| k1 | 讀 `_run_bound_tests`:沒有 `run_cmd` 記 no-cmd 後 continue;`_bound_tests_check` 把 no-cmd 放進 not_run、狀態仍是 green | HIT 採信 |
| k2 | 讀 `_spec_gate_push_one`:留痕裡的測試重跑,非綠就擋並 `_auto_escape` | HIT 採信 |
| b7 | 讀 `_test_ref_method`:預設 dotted=True 取最後一段;`_classify_one` 用 dotted=False 整串比 | HIT 採信 |

其餘條目的引句都錨定、佐證的程式位置 refcheck 都存在,照報告採信。

### 先查世界

- PRIOR-ART:守衛的設定壞掉時該擋還是放(b1、k1、i2、c5)。查「fail closed / fail open、invalid config、gate」。政策引擎與守衛類工具的說法一致:設定檔不在或格式錯時要擋,而且放行的失敗要看得見,不然是安靜的繞過(https://shadowauditlabs.github.io/shadowaudit-python/concepts/fail-closed-enforcement/ ;https://oneuptime.com/blog/post/2026-07-25-gatekeeper-fail-open-fail-closed/view)。採用:表有錯記在平台資料、用到的地方判紅,範圍限在寫錯的平台;「只寫表不寫平台指令」整類不支援。不採「載入時丟例外」:這個專案裡那條路在合約測試閘是不擋。
- PRIOR-ART:走測試檔時怎麼避開副本(b2)。查「test discovery、gitignore、nested worktree、duplicate tests」。pytest 預設不遞迴進點開頭的資料夾與 build、dist、node_modules、venv(https://docs.pytest.org/en/9.0.x/example/pythoncollection.html);沒查到測試工具直接讀忽略清單的文件(搜尋結果只有 pytest 的收集選項)。採用「問版控哪些檔看得到」:本專案新增告警閘已用同一條 git 指令,比再加一份資料夾名清單可靠(名單會漏,例如 out、target、放在別的名字底下的工作樹)。排除:擴充略過清單。
- PRIOR-ART:根目錄廣播加關掉「篩不到就失敗」(w1、w2)。查「Gradle failOnNoMatchingTests、init script、multi-project、--tests」。論壇串的解法是在測試任務的篩選設定關掉這個開關(https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835 ;https://discuss.gradle.org/t/how-can-i-make-the-test-task-run-a-given-test-that-exists-in-only-one-subproject-without-failing-in-all-others/4171);Lucene 關掉之後另在結尾檢查至少跑到一支(世界席取得的 https://apache.googlesource.com/lucene-solr/+/refs/heads/LUCENE-9670/gradle/testing/fail-on-no-tests.gradle)。不採:要動使用者的建置,而且會讓過濾探針永遠探不過;寫進〈依據來源〉當比較過的替代方案。
- PRIOR-ART:合成的平台名、人裁與空窗期、結果列與帳本、回退說明(c1、c2、b4、b8、i1、i3、i4、k3、k4、k7、k8)。這幾組是本工具內部資料形狀與流程的一致性問題,外面沒有對應的做法可查;沒有上網查,依程式現況定:不造合成名字、人裁留給後半、模組欄在既有的統一出口加、回退節照各席指的補。
- PRIOR-ART:依據來源對不上(w3、w4、w5)。照世界席取得的頁面改:任務命名的依據改指實測紀錄;Bazel 換成現行頁(https://bazel.build/concepts/build-ref);PIT 改成「帶套件的萬用字元樣式」(https://pitest.org/quickstart/commandline/)。

### 處置

- 折入(40 條):c1–c6、b1–b5、b7–b9、i1–i4、i6–i8、r1–r3、k1–k4、k6–k8、a1–a4、w1–w5。對應的改動見計劃〈審計修正紀錄〉與各節。
- 接受(3 條,都是原報 minor):
  - k5:上線前的舊帳本列沒有模組欄,仍替同名測試背書。背書只提醒不擋、舊列無從補模組;寫進〈不做〉。
  - b6、i5:多平台設定下 `test.module_cmds` 不生效而且沒提醒。這是 `test` 整段不生效的既有行為,結果是回到「找不到」的紅、不是假綠;寫進說明文件,提醒留給第六批設定產生。
- 重現不到:無。
- 沒做的一步:折入後沒有另派便宜代理只看差異核對鏡像段;改動幾乎是整份重寫,由 r2 全新的席位讀全文。
