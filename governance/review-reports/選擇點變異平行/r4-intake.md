# 選擇點變異平行 設計審 r4 收貨紀錄(跑滿後破例加開)

## 收貨(2026-12-03)

七席(含世界鏡頭席)全部交回後才一次存檔:正確性 6、邊界 3、相容 6、資源 3、通才 5、架構對齊 3、世界 5,共 31 條;blocking 共 15 條(各席總結句:4、2、2、2、1、3、1)。七份都已正規化,quote-check 全數錨定,refcheck 全部對得上;編排者機械重現不到的 0 條。資源席實跑確認:子程序被 SIGKILL 後 `_kill_run` 開的測試程序變孤兒、逾時不再生效。多席明說停止檔形狀本身對(通才席對照紀錄、邊界席對照紀錄),本輪 major 都在「停止檔怎麼接上既有中斷旗標與準備階段」。

## 根因分組與處置(31 條全折)

| 組 | 條目 | 根因 | 折法 |
|---|---|---|---|
| 停止檔接線 | A1、C1、B1、K1、C2、R1、C3、W2、R3、B2 | 停止檔只接在 `stop()`:`interrupted` 不設、準備階段(合批編譯、覆蓋分析、合併快篩)不看、主程序被 SIGKILL 沒人建檔、建檔失敗被吞 | **統一規則**:子程序模式開一條 daemon 監看執行緒,每秒看「執行中」標記(極性反過來:主程序開跑前建 `RUN`,要停就刪它;刪檔不需空間,資料夾被刪也算停)與 `os.getppid()` 有沒有變;任一成立就走跟第一個訊號完全相同的那支 `_on_first`(收合併快篩與準備物件的程序),並設「看過停止」旗標,`interrupted = bool(st.got) or 看過停止`;第一次只觸發一次,不算進強制結束的次數。主程序建 `RUN` 失敗就不平行、照單份 |
| 主程序訊號 | W1、G1、B3、C6、K3 | `timeout` 對主程序直接加群組各送一次;設定 ≥2 但算出 1 份時前置階段變延後、提示與 `force_msg` 不對 | 主程序 2 秒內同號訊號只算一次;確定份數 ≥2、建好暫存資料夾與 `RUN` 之後才進延後模式,份數 1 完全走現行路徑、不交 `st`;平行時才改 `force_msg` |
| 存活清單與輸出 | C4、C5 | 既有存活清單讀整個範圍,各份會印全部且漏帶過去的行;「有存活」提示與中斷說明重複或印錯 | 子程序模式把清單縮到 `--only` 的行;主程序補印帶過去與截掉的行;S6 斷言每個存活行恰好出現一次;「有存活」提示與「中斷/還有 N 個沒跑」說明抽共用小函式、主程序依合成結果印一次 |
| 回傳碼 | A3 | 主程序重寫一份 rc 規則 | `_choice_kill_report` 末行抽成 `_choice_kill_rc(…)` 純函式,單份與主程序共用;S15 加同輸入 rc 相同的對照 |
| 統計 | A2、K2、K6、G4 | `interrupted` 不在 `_gov_row` 白名單;舊帳那行怎麼印;中位數比較噪音大 | 白名單加 `interrupted`、批次取任一為真;沒有任何 `batch` 列整行不印;RETIRE-IF 與天花板寫明那行只是粗篩,觸發後先看 S14 逐筆比對 |
| 寫帳範圍 | G2、K5 | 平行只走 `_gate_event`,改四個寫入器範圍太大;共用函式介面沒定 | 只改 `_gate_event` 的版控分支,其他寫入器另案(〈不做〉寫明);共用函式收已編好的位元組、回 `(ok, 原因)`;〈回退〉補 Windows 換行差異 |
| 設定與資源 | K4、W3、W4、G5 | 不合法值要提醒與「不印任何一行」矛盾;cgroup 路徑對不上當不限;`PYTHON_CPU_COUNT` 覆蓋;記憶體提醒的 cgroup 走訪不值 | 「不印資源相關的行」;自己那層目錄不在就退到掛載點,再不行算 1 份;註明環境覆蓋並印一行;記憶體提醒只讀實體記憶體 |
| 孤兒上界 | R2 | 「測試程序跑到逾時」不成立:逾時由子程序計時,子程序死了就沒人計 | 照實改寫〈不做〉〈天花板〉:子程序被 SIGKILL 時測試程序無上界,跟單份 lumos 被 SIGKILL 時相同 |
| 出處 | G3、W5 | parallel_tests 做法相反;Dynamo 引錯頁;Infera 只講排空;CS61 連結 | 照世界席核對結果改寫四列 |

## 先查世界

PRIOR-ART:停止檔接線——世界席讀 GNU `timeout.c`:先送被監看的程序、再送整個群組(主程序收兩次);GitHub Actions 取消只送進入程序、約 10 秒後殺整棵樹;子程序判父程序死掉用 `getppid()` 是 POSIX 通用做法。採:監看執行緒看「執行中」標記與 `getppid`、主程序 2 秒去抖。來源 https://raw.githubusercontent.com/coreutils/coreutils/master/src/timeout.c 、https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-cancellation
方向:對 — 停止檔(合作式旗標)這個形狀本輪多席確認成立(NVIDIA Dynamo 架構頁:排空後設 `shutdown_event` 發起取消 https://docs.nvidia.com/dynamo/latest/knowledge-base/concepts/fault-tolerance/graceful-shutdown-architecture ;AMD Infera 先排空再停 https://rocm.docs.amd.com/projects/infera/en/latest/features/graceful_shutdown.html ),本輪 major 都是接線,用「監看執行緒走同一支 `_on_first`」一條統一規則收掉,不再換形狀。
PRIOR-ART:設定與資源——cgroup v2 `cpu.max` 只在父層開了控制器才存在、容器裡路徑可能對不上(https://docs.kernel.org/admin-guide/cgroup-v2.html 、OpenJDK serviceability-dev 郵件串);`os.process_cpu_count` 會被 `PYTHON_CPU_COUNT`、`-X cpu_count` 覆蓋(https://docs.python.org/3/library/os.html#os.process_cpu_count )。
PRIOR-ART:其餘組是本 repo 內部對齊(`_on_first`、`_choice_kill_report`、`_gov_row`、`_gate_event`)。

## 鏡像核對

派便宜代理只看折入改動與 r4-intake 核對:舊說法沒有殘留,編號與引用一致(條款 34 條、預期值表 34 列),表上每條折法都找得到;唯一隱含處「份數 1 不交 `st`」補成明文。
