---
type: project
status: doing
created: 2026-12-04
updated: 2026-12-04
tags:
  - type/project
  - status/doing
  - scope/stack-knowledge
lands_in:
  - Systems/android-e2e-acceptance
related:
  - "[[Projects/Android逐層診斷_計劃]]"
  - "[[Projects/Android診斷證據接入_調研]]"
  - "[[Projects/原生記憶體增長提示_計劃]]"
---
# AndroidCLI效能錄製接入_計劃

白話:Google 出了給 AI 用的 `android` 命令列工具(1.0 在 2026-05-19 發表),裡面有錄效能與記憶體快照的指令;同時我們釘住的官方效能 skill 也更新了三次。這份計劃分三段:先把分析端升到新版(不用裝置就驗得了),再在實機上比「官方 CLI 錄」跟「我們現在的錄製腳本錄」能不能互換,最後才談要不要接正式環境的崩潰與記憶體資料(要人裁)。

WHY:分析端先升版、錄製端暫不動 [出處:2026-12-04 使用者「開始」] [因:分析端可以拿舊收據的錄製檔離線逐字比對,錄製端要實機才驗得了,而這天沒接裝置] [不選:兩端一起升(錄製端沒驗就換,違反 skill「換版要重驗」)] [代價:收據的 tooling 會出現分析 v58.3、錄製 v57.2 兩個版本]
WHY:Android CLI 只考慮接 L1 的系統追蹤錄製與 L3 的 Java 快照,不碰 L0 與 L2 [出處:2026-12-04 讀 android 1.1.16919734 的 profiler --help] [因:CLI 的 profiler 只有 systemtrace、heapdump、session 三個子指令,沒有 Macrobenchmark,也沒有 CPU 呼叫堆疊取樣(simpleperf/cpu_profile 那種)] [不選:整套改用 CLI]
WHY:Journeys 不取代 Maestro 流程 [出處:2026-12-04 讀官方 android-cli skill 的 Running journey tests 段] [因:Journey 是 XML 寫的自然語言步驟,由代理看畫面自己判過不過,同一流程每次判法不保證一樣,當不了推送前的檢查]
PRIOR-ART: Google Android CLI 1.0(`android profiler systemtrace` 可加 `--enable compose.recomposition` 直接錄 Compose 重組;`android profiler heapdump capture --type=perfetto` 錄 Java 快照;`session terminate` 會還原裝置);官方 android/skills 的 android-profiler skill 與 performance/anr-audit-and-fix。採用:分析端照官方升版;錄製端拿 CLI 跟現有腳本實機比對後再決定。不採:Journeys、`android studio` 系列(要開著 Android Studio,不適合無人看顧)。
RETIRE-IF: 實機比對時 CLI 錄的檔跑不出跟現有腳本同一組查詢結果(XML/Compose 歸因四類或快照類別計數差超過一成),或 CLI 在兩台以上裝置錄製失敗——就放棄第二段,錄製端維持 Perfetto 腳本,這份計劃改 done 只留第一段。
WHY:錄製預設照舊用 Perfetto 釘版腳本,不換成 android CLI [出處:2026-12-04 實機比對 [[Verification/2026-12-04_AndroidCLI錄製與現有腳本實機比對]]] [因:兩種錄法查出來的答案等價,換了沒有多抓到東西;CLI 經 Homebrew 更新、版本釘不住,收據的 tooling 對不回一個固定版本;CLI 錄 Compose 重組要專案先升 runtime-tracing 1.13 以上,省不掉加套件那一步] [不選:預設改 CLI] [代價:Perfetto 錄製腳本要自己釘版與升版]
REVISIT:2027-01-31 現有系統追蹤錄製設定(android-stability-record.pbtxt)沒錄叫醒資訊與 CPU 時脈,記憶體與穩定性收集的凍結幀走 L1 時追不了喚醒鏈;評估加 sched_wakeup 與 cpufreq 事件,要改範本就照常開計劃、跑測試
REVISIT:2027-01-15 問使用者要不要接 `android signals`(Firebase Crashlytics 的正式環境崩潰、ANR 與記憶體不足快照);快照含真實使用者資料,沒有人裁的保存規則不接

## 第一段:分析端升版(2026-12-04 完成,不用裝置)

- 官方 android-profiler skill 釘到 `7f7b21730a605d112ca9f79b6e40105ce7b670ee`(2026-11-23);效能相關目錄跟 11-15 那版內容相同。
- trace_processor 從 v57.2 升到 v58.3。
- 錄製腳本照舊釘 v57.2 標籤;官方新版寫的是 Perfetto `main`,我們不跟。
- 驗法與結果見 [[Verification/2026-12-04_Perfetto分析端v58.3離線重驗]]。

## 條款

- [S1] 當 skill 指定分析端版本時,skill 的工具表應釘 trace_processor v58.3 與官方 skill 提交 7f7b2173,錄製腳本維持 v57.2 標籤 [manual:讀 lumos-android-evidence 的 SKILL.md 工具表與 reference.md 的 tooling 範例]
- [S2] 當分析端升版後重跑舊收據時,每份收據的 rerun.sh 應回 0 且輸出跟舊版逐字相同 [manual:對 macrobench-lab 五份收據各用新舊兩個 TP 跑 rerun.sh 並 diff,結果見驗證紀錄]

## 第二段:CLI 錄製替換實驗(要實機)

做法:同一台實體裝置、同一個情境,各錄一次再跑同一組查詢比。

1. L1:現有做法(Macrobenchmark 留下的 Trace)對照 `android profiler systemtrace start --package <套件> --duration <秒> --enable compose.recomposition -o <檔>`,跑 XML/Compose 歸因查詢,比四類比例與 `top_compose_fn` 有沒有出來。重點是 CLI 開了重組錄製之後,能不能省掉專案加 runtime-tracing 套件再重跑那一步。
2. L3:現有 `java_heap_dump` 對照 `android profiler heapdump capture --process <套件> --type=perfetto -o <檔>`,跑快照類別計數與支配樹查詢比。
3. 每次錄完用 `android profiler session list` 確認沒有殘留,記下 CLI 還原了哪些裝置設定。
4. 開跑前一律帶 `--no-metrics`(CLI 預設會回傳使用資料)。

### 結果(2026-12-04 實機)

- L1:四類拆時間比例兩種錄法一致(Compose 8–10%、管線 88–89%);CLI 多錄了叫醒資訊與 CPU 時脈;`--enable compose` 因專案沒用 runtime-tracing 1.13 以上被 CLI 自己拿掉。
- L3:兩種快照的類別數、物件數、App 自己的物件與支配樹前三名都一致,沒有類別差超過一成。
- 撤除條件沒有觸發(沒有超過一成的差、沒有錄製失敗),但依上面那條決定,預設不換;CLI 可在沒有 Perfetto 腳本的機器上當替代錄法。
- 細節見 [[Verification/2026-12-04_AndroidCLI錄製與現有腳本實機比對]]。

## 第三段:正式環境資料(要人裁)

`android signals` 要 `android auth login` 登入有 Firebase 權限的帳號,只對用 Crashlytics 的專案有用;記憶體不足快照下載下來是 Perfetto 檔、含真實使用者資料。跟 skill「沒有人裁的保存規則不錄 L3」同一條線,所以要先裁才動。

## 實務隱患

- 已排除:金流:只改工具釘版與分析程式版本,不碰任何付款流程
- 已排除:對外送出:第一段不呼叫外部服務;第二段 CLI 預設會回傳使用資料,實驗一律帶 `--no-metrics`,錄製檔照 skill 規定不上傳
- 已排除:不可逆:改的是 skill 文字與釘版,還原提交就回到 v57.2;裝置端設定由 CLI 的 session terminate 還原、第二段另記
- 已排除:守衛面:沒有改任何推送閘、測試或檢查程式,只改診斷流程用的工具版本

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| Android CLI 1.0 與子指令清單 | Google 官方部落格與指令文件 | https://developer.android.com/blog/posts/android-cli-now-stable-1-accelerate-developing-for-android-using-any-agent |
| profiler 子指令的實際參數 | 官方文件那幾頁網址錯接到 Studio 介紹頁,改讀本機 CLI 說明 | 實測 2026-12-04:在 android 1.1.16919734 跑 profiler systemtrace/heapdump/session 各子指令的 --help |
| 官方 skill 升版內容 | android/skills 的 profilers 目錄差異(trace_processor v57.2→v58.3、分析流程與 SQL 參考改寫) | https://github.com/android/skills |
| signals 的資料與登入要求 | 官方 signals 指令文件 | https://developer.android.com/tools/agents/android-cli/commands/signals.md.txt |
| CLI 錄製與現有錄法等價 | 同一台實機交錯各錄兩次、跑同一組查詢 | [[Verification/2026-12-04_AndroidCLI錄製與現有腳本實機比對]] |
| 分析端升版不改結論 | 五份舊收據 70 條查詢加三支範本查詢新舊逐字相同 | [[Verification/2026-12-04_Perfetto分析端v58.3離線重驗]] |
