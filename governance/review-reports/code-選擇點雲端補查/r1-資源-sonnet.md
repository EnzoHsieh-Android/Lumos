severity: minor

### F1 補查看整條分支,但列檔、判要不要求仍只有共用的 30 秒,超時後叫人重跑
severity: minor
blocking: 否
file: `scripts/lumos:118540`
引句:「fix = self.fix("retry", "照這句修好再推;git 逾時就等機器閒一點再推")」
依據: repro: 臨時 C# 專案(200 支檔、每支 200 行),載入主程式後把 `_KT_SIT_BUDGET` 調成 1.0,跑 `cmd_choice_ci`
```
  [_choice_changed] took=1.4s at=1.8s deadline_left=-0.4
[choice-ci] 選擇點對帳:改到 200 支——沒查成 200
    • [選擇點] 沒查成·環境:判不了要不要求:git cat-file 讀不到 eef4e14ca4b7 的檔大小(200 支檔)
        → 重跑這個工作;連續兩次都這樣就把這句回報給 Lumos
```
- **哪裡**:`locate` 設的 `self.deadline` 是現在加 30 秒。列改動檔、讀平台設定、逐檔讀內容與剝註解、判計劃全部共用這一份,不吃 600 秒總時限,也沒有放大 4 倍。計劃〈時限〉寫的是「其他段落…各 30 秒」。
- **壞在哪**:補查的範圍是整條分支,比本機推送大。分支夠大時這 30 秒用完,下一步卻是「重跑」。同一條分支重跑結果相同,訊息也沒叫人拆合併請求。
- **規模 ⚠**:未在原本的 30 秒下重現,只用調小時限重現。本機實測 2500 支檔、共 75 萬行時,`_choice_changed` 花 8.2 秒。要到百萬行級,或雲端機器明顯較慢,才會撞到。

### F2 第二個語言的整批掃描在補查時可能只分到 0.5 秒
severity: minor
blocking: 否
file: `scripts/lumos:112098`
引句:「batch = min(_CHOICE_CI_BATCH / _CHOICE_BATCH_SHARE, max(1.0, self.end - time.monotonic())) if self.ci else max(1.0, left)」
依據: repro: 假時鐘,Kotlin 加 Swift 兩個語言,讓第一個語言花掉 200 秒,記下 `_choice_scan` 拿到的時限
```
lang=kotlin scan_timeout=120.0 整批最多=60.0 整次剩=600.0
lang=swift scan_timeout=1.0 整批最多=0.5 整次剩=400.0
```
- **哪裡**:兩個語言共用 `scan_end`,它等於開始時間加 120 秒。第一個語言遇到卡住的檔時,整批用掉 60 秒後退回逐檔,總共很容易超過 120 秒。
- **壞在哪**:第二個語言的整批只剩 0.5 秒,雖然總時限還有 400 秒,仍被迫整個語言逐檔開程序。檔多時會把總時限吃完,叫人拆合併請求,而整批本來掃得完。計劃寫的是「整批一次掃最多 60 秒」,每段取自己的上限與總剩餘較小者。

### F3 流程那一步最多可跑 20 分鐘,所在工作整個只有 30 分鐘
severity: minor
blocking: 否
file: `configs/new-project/ci/tail.yml:19`
引句:「timeout-minutes: 20」
依據: file: `configs/new-project/ci/head.yml:13`
- **哪裡**:這一步接在同一個 `check` 工作的最後。該工作是 `timeout-minutes: 30`,前面還有建置與測試(Gradle 或 `dotnet test`)及其他檢查。補查本身最多約 10 分鐘的總時限,加約 3 分鐘的其他段落,再加下載。
- **壞在哪**:前面的步驟用掉約 17 分鐘以上、分支又大時,整個工作先被平台砍掉,不會印任何下一步。計劃說這一步的上限要比前兩項長,理由正是避免這件事,但工作層級的上限沒跟著放寬。

### F4 整批最多 60 秒的封頂沒有測試抓得到
severity: minor
blocking: 否
file: `scripts/lumos:111243`
引句:「_CHOICE_CI_BATCH = 60.0」
依據: file: `scripts/lumos_tests/test_choice_cloud.py:329`
- **哪裡**:測試裡用到 `_CHOICE_CI_BATCH` 的只有 S9 的 `tight`,同時把 `_CHOICE_BATCH_SHARE` 設成 0.001。S8 只斷言倍數 4 與總時限 600。
- **具體改壞**:把 `batch` 那行改成 `max(1.0, self.end - time.monotonic())`,拿掉封頂。S9 的整批時限變成約 600×0.001=0.6 秒,假工具每支慢 2 秒,照樣退回逐檔並判出三支。這是讀測試推演的,我沒有跑測試。
- **壞在哪**:改壞後,一支卡住的檔會讓補查先白等約 300 秒。

### 資源鏡頭其他逐項結果(沒有另立發現)
- **子程序收尾**:新路徑的語法樹工具仍走 `_choice_scan`、`_lint_wt_begin`/`_lint_wt_end`、`_lint_wait`。新加的 git 呼叫走 `_lens_git`,有逾時。沒看到新的孤兒程序來源。
- **二次方與記憶體**:`_choice_files_without_plan` 一次算好連結與家,逐檔查表。200 支檔、4 萬行的整次補查實測 6.9 秒,掃完後的判定與列印約 0.5 秒。
- **本機推送**:掃描時限數字沒動。`_choice_files_without_plan` 只在碰到的計劃全是舊的時才算。原本放行而現在要掃描的推送會多花掃描時間,這是範圍 9 的預期行為。

### 固定席節點
- **lumos-cli-lifecycle(re-inject 保留區塊外內容)**:不破壞。diff 只改 `_vendor_toolchain` 呼叫 `_vendored_manifest_write` 的參數,沒碰 `_reinject_all`。
- **bound-tests-gate(綁定測試紅就擋)**:不破壞。`code-loop check` 的判定沒改,CI 只是多一步。
- **guard-kill(rc 優先序、`--json` 純淨)**:不破壞,diff 沒碰 `cmd_guard_kill`。
- **lumos-cli-read(search 排除 superseded)**:不破壞,diff 沒碰 search。
- **pitfalls-code-loop(★RISK★)、專案檢查總表、測試執行器、code-loop main-direct 事故**:這次只加檢查列、流程步驟與測試檔,沒改分級與留痕判定。資源面沒有影響。
- **其餘超出上限只列名的節點**:我沒有逐篇打開。
- **新增殘留**:我讀到的 diff 部分沒有新的殘留索引或問答列,所以答「沒有新增」。
- **證據包**:0 筆,無可答。

實驗只在我自己的臨時目錄做,已刪除。沒有跑測試,也沒有改 repo。

最高等級:minor
