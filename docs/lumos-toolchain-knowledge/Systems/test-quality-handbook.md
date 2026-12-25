---
type: system
status: doing
created: 2026-10-07
updated: 2026-11-24
responsibility: 固定手冊兩臂試行與證據歸因；只測隔離的小型題目，不推論所有語言或模型
self_audit: GPT-6-Codex-clean-agent/2026-10-07
aliases: []
about_code:
  - governance/eval/test_quality_handbook.py
  - governance/eval/test_test_quality_handbook.py
  - scripts/test_lumos.py
tags:
  - type/system
  - status/doing
  - scope/evals
summary: |-
  WHY: 凍結兩臂與題目後才量測手冊效果 [出處:2026-10-07 使用者要求先實驗再決定推送] [因:掃描器考卷通過不能證明模型會讀取或遵循規範]
  PITFALL:測試造的帳或資料寫死日期、被測指令又只看近 N 天時,日子一過整批掉出窗外,測試在沒人改程式的那天突然翻紅 [出處:2026-10-23 t_gov_denoise 與 t_gov_adversarial_increment 同天翻紅,帳日期 2026-07-24、gov 預設近 90 天] [根因:測試資料用絕對日期,被測行為用相對今天的時間窗] [修法:測試函式內 import datetime,日期取今天往前幾天(跟檔內其他相對日期的測試同寫法)] [test:t_gov_denoise]
  PITFALL:測試驗的是分類結果,卻跟著產品的總時間預算跑,CI 並跑變慢時後面的項目被歸到「預算用完、略過」,測試在沒人改程式時翻紅 [出處:2026-11-24 主線 CI 合併加速功能後 t_dispatch_lens_spec_mode_core 連兩次紅] [根因:逐檔 impact 每支約 7 秒、預算 30 秒,斷言只看 too_generic 不看 skipped_files] [修法:只驗分類的測試在呼叫期間把預算調寬、finally 還原;預算用完的行為留給專門那支測試驗] [test:t_dispatch_lens_spec_mode_core]
related:
  - "[[Systems/test-quality-scan]]"
verified_by:
  - "[[Verification/2026-10-07_測試手冊措辭兩臂試行]]"
  - "[[Verification/2026-10-07_手冊人工推導與原生路由重驗]]"
  - "[[Verification/測試品質分支推送前修復驗證]]"
  - "[[Verification/測試品質分支第二輪修復驗證]]"
  - "[[Verification/測試品質第四輪修補驗證]]"
---
# test-quality-handbook

## 判準與限制

WHY: 入口與行為分兩道量測 [出處:[[Projects/測試品質掃描試行_計劃]]] [因:強制載入後的好表現不代表會自動載入]。入口先用技能目錄與 Read 模擬描述選擇，行為則在兩臂提供相應規範。原生 Skill 及真實專案的推論需相應證據。

WHY: 只執行受限的 unittest 題目 [出處:2026-10-07 手冊效果固定試行] [因:生成測試不是可信程式，試行只需固定斷言與函式呼叫]。這是考卷語法限制，不是通用 Python 沙盒；不在允許語法內的測試列無效，不當成品質不良。零測試、錯誤基準與匯入錯誤不算故障被抓到。

WHY: 新措辭組合只比較整體效果 [出處:2026-10-07 使用者三點提醒] [因:正面目標與逐項完成條件同时改動，沒有拆臂就不能歸因單項]。兩次重複僅支援小型試行觀察；舊新版皆滿分的題目記無鑑別力。

## 本篇的檔案邊界

- `governance/eval/test_quality_handbook.py` 的固定題目、版本凍結與有效場次取捨歸本篇；手冊與掃描器來源脈絡另見 [[Systems/test-quality-scan]]。
- `governance/eval/test_test_quality_handbook.py` 的獨立控制案例歸本篇，重點是抓錯歸因與無效结果不混為成功。

PITFALL: 初批事件彙整中止導致行為對照資料不齊 [出處:2026-10-07 固定手冊試行 v1 instrument-disposal] [根因:事件的 message 可為文字，彙整器假設全部是物件] [repro:python3 -m unittest discover -s governance/eval -p test_test_quality_handbook.py -v]。儀器修訂保留首批，解析前先保存原始事件；最終納入範圍以驗證紀錄的場次清單裁定，不以模型會談 valid 直接宣稱實驗有效。

WHY: 候選措辭暫留實驗材料 [出處:[[Verification/2026-10-07_測試手冊措辭兩臂試行]]] [因:固定指標無提升且事後探查有覆蓋缺口，措辭清楚不能代替測試抓錯證據]。原規範持續使用；採用候選需另批獨立留出與原生路由證據，重驗條件見驗證紀錄。

## 本批重驗取捨

WHY: 首次生成與回饋後修訂分開 [出處:2026-10-07 使用者要求繼續獨立題與原生路由重驗] [因:模型看見固定故障報告後補齊測試，會遮住手冊對初次生成的差異]。主要觀察是第一次 verify 回饋前的完整測試，最終交付另報；評分仍沿同一固定題目判準。

WHY: 原生描述用最小 project skill 對照 [出處:Claude Code 官方 skills 文件及本機原生preflight-v2] [因:全域安裝版與其他技能會影響選擇，須先固定可見目錄再比較描述]。臨時技能body與手冊相同，只有description不同；結論限該宿主與孤立目錄，不代替完整Lumos部署或Codex路由。

PITFALL: 正常有限迴圈被考卷語法拒絕會使測試效果失去可比性 [出處:[[Verification/2026-10-07_手冊人工推導與原生路由重驗]]] [repro:python3 -m unittest discover -s governance/eval -p test_test_quality_handbook.py -v]。保留原始分數與生成版本，補齊固定字面值迴圈語法後對兩臂全部草稿一致重算，不能把語法不支援算成品質差。

PITFALL: 模型命令逾時只停止claude直屬程序，子工作者仍可能繼續消耗 [出處:code-test-quality-native-push/r1-資源-codex.md r2] [防回歸:test_model_timeout_stops_worker_without_paid_call]。控制使用PATH前置可確認的fake claude，真的生成工作者再逾時、確認停止，不消耗模型額度。模型命令使用獨立POSIX程序群組；本次不延伸Windows資格。語法限制與模型提交計分分開，沿既有固定題grammar，不宣稱一般Python沙盒。


## 模型程序清理控制的歸屬

WHY: 模型程序清理控制回到 handbook 自有測試入口 [出處:code-test-quality-native-push/r2-架構-codex.md、r2-defender.md] [因:原先修正關卡經 CLI 控制已守住，但只跑本模組控制的日後維護會漏驗；此為所有權補齊，不宣稱已證 runtime 回歸]。獨立 fake executable 先驗實際 worker 啟動，再觀察逾時後停止；既有 grader 控制同一入口執行，runner 入口為 t_test_quality_handbook_controls。

WHY: `scripts/test_lumos.py` 在此節點主要負責 t_test_quality_handbook_controls 的總測試入口，把手冊獨立控制接進推送前既有測試器；摘要裡測試寫法類的 PITFALL 也會用 `[test:]` 綁到它載入的個別測試(測試本體在 `scripts/lumos_tests/` 的分檔)（例：t_dispatch_lens_spec_mode_core）。來源：第二輪入口驗證。

PITFALL: 只在 launcher 本身仍存活時清理程序群，會漏掉「launcher rc1、關閉管線的 worker 繼續跑」；直接 child 已退出不代表同群 descendants 結束。第四輪改為 `model_command` 返回前一律清理自己建立的 POSIX 程序群，timeout 與一般錯誤各有 fake worker 控制；證據見 [[Verification/測試品質第四輪修補驗證]]。Windows 資格仍不在本輪範圍。

PITFALL: 模型已正常退出、但留下繼承 stdout 的子程序時，`model_command` 會等管線 EOF 等到逾時，整場被記成 model-timeout 無效 [出處:code-test-quality-r4-repair/r3-架構對齊-sonnet.md ARC-1、r3-defender-A-opus.md] [根因:handbook 自寫一份 Popen＋communicate 清理，CLI 收證修好「已退出 launcher 被誤判逾時」時這份沒跟著改] [防回歸:test_exited_model_with_stream_holding_worker_is_not_timeout、test_model_timeout_keeps_partial_stream]。`model_command` 改走 [[Systems/test-quality-cli]] 的共用 runner，逾時仍轉成 `subprocess.TimeoutExpired` 並帶部分輸出，呼叫端不變；manifest 另記共用 runner 的 `process_runner_sha256`。歷來 61 份事件檔最大 72 KB，共用的 10 MiB 輸出上限不影響既有場次。

PITFALL: 模型命令改走共用 runner 後，輸出超過 10 MiB 的 ValueError 沒人接，整場評測以 traceback 中止、那一場的場次紀錄也沒寫出 [出處:code-test-quality-r4-repair/r4-回歸正確性-sonnet.md REG4-1、r4-邊界資源-sonnet.md BND4-2、r4-測試殺傷力-sonnet.md MUT4-1] [根因:run_model 只接逾時，修前自寫版沒有輸出上限] [防回歸:test_model_output_over_limit_is_invalid_session_not_abort]。現在記成 rc 為空、stderr 標 model-output-rejected 的無效場次並照樣寫檔，超量的原始內容不保存；SIGTERM 中斷仍往上傳。

PITFALL: 模型逾時清理控制原本只給 1 秒預算，全套並行跑時假模型的直譯器啟動加上開 worker 可能超過 1 秒，worker 在登記之前就被收掉，前置斷言「worker 確實啟動」落空而偶發紅 [出處:2026-10-09 測試品質分支推送前全套第 2 片、r4-測試殺傷力-sonnet.md 的負載觀察] [根因:逾時預算貼著程序啟動時間] [防回歸:test_model_timeout_stops_worker_without_paid_call、test_model_timeout_keeps_partial_stream]。預算放寬到 5 秒，假模型睡 60 秒仍必然逾時；只殺直屬程序的變異照樣紅在 worker 存活斷言。同形的「逾時後保留部分輸出」控制（手冊與 [[Systems/test-quality-cli]] 各一支）也一起放寬到 5 秒。
