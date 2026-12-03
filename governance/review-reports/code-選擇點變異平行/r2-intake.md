# code-選擇點變異平行 代碼審 r2 收貨紀錄

preflight-4: ran

## 收貨(2026-12-03)

九席全部交回後才一次存檔:正確性 1、邊界 2、資源 1、通才 0、架構對齊 2、測試合約 4、測試合約二 4、規格符合 3、資安 0,共 17 條;major 4 條(測試合約 T1、測試合約二 T1/T2/T3)。九份 report-normalize 都不用改。

- 測試合約二席原報 T3 寫 `severity: major` 卻標 `blocking: 否`,兩欄矛盾;退回該席自己重判,交回改成 major + blocking:是並附判準理由,存的是重判後全文。
- 架構對齊席最後一行結論在它下一則訊息、通才席的補充(背景 `-k choice_kill_parallel` 158 passed)也在下一則訊息;兩段都是同席原文,原樣接在各自報告尾端,沒改報告本體。
- 資安席自報探針在系統暫存區另建兩個 `seatp-` 資料夾並已用字面絕對路徑刪除(派工詞給的位置之外);`/tmp/lumos-seat-work/code-選擇點變異平行/` 收貨時已空。

審材:`r2-snapshot.patch`(merge-base cd87c1188 → 50fe9fdcb,限 docs/lumos-toolchain-knowledge 與 scripts,4044 行);分包 `r2-pack-code.patch`(-U3,1373)、`r2-pack-test1.patch`(825)、`r2-pack-test2.patch`(891)、`r2-pack-notes.patch`(622);修補差異 `r2-repair.patch`(838,按檔切三片)。各席 `--reviewed` 一律填 `r2-snapshot.patch` 的指紋。

## 編號對照(撞號改記)

| 席 | 報告編號 | 帳上編號 |
|---|---|---|
| 正確性 | A1 | A1 |
| 資源 | S1 | R1 |
| 邊界 | B1、B2 | E1、E2 |
| 架構對齊 | B1、B2 | C1、C2 |
| 測試合約 | T1–T4 | T1–T4 |
| 測試合約二 | T1–T4 | U1–U4 |
| 規格符合 | X1–X3 | X1–X3 |

## 機械重現

| 條目 | quote-check | 重現 | 結果 |
|---|---|---|---|
| C1 | 「這種子程序的 pid 不是群組編號,_BtProcs.reap / launch 的 _kill_proc_group 走退回路徑…」跨兩行合成一句 | r2-snapshot.patch 第 1881–1882 行,相鄰兩行原文都在 | HIT,採信 |
| A1/R1 | 全錨定 | 兩席各自用替身 getppid=1 跑 `_ChoiceShardWatch.tick()` 五次皆 False | HIT,兩席獨立一致 |
| U1、U2、U3、T1 | 全錨定 | 席位附複本改壞→測試照綠/整支被殺的指令與輸出;修補代理先寫紅測試時再重現一次 | HIT(席位重現),修補時複核 |

## 修補因果(regression)

各席對每條都附了修前修後對照或說明:A1/R1、E1、E2、U2、U3、U4、C1 兩版行為相同(原有漏查);T1、U1 是 r1 修補新加的行為或測試缺守衛(修補新增行為沒測到,不是把原本對的弄壞);X1 是 r1 修補有意改了行為、條款沒跟上。沒有「修補把原本對的弄壞」的證據 → regression-set none。

## 根因分組與處置(本輪有 major,minor 一律折;17 條全折)

| 組 | 條目 | 折法 |
|---|---|---|
| 測試抓不住改壞(major 組) | T1、U1、U2、U3、T2、T3、U4 | 每條補能翻紅的斷言;**整族掃**:這次分支新寫的每個判斷式逐條件各改壞一次(不只被點名的),沒紅的補案例;所有對自己 `os.kill(getpid…)` 的測試搬進子程序;時間門檻改成直接量間隔或釘常數 |
| 監看認錯父程序/殘留環境 | A1、R1、E1 | 主程序 pid 由環境帶進子程序,監看比這個值;RUN 標記一開始就不在 → 不當子程序模式並說明原因 |
| 提示說反 | E2 | 只在覆蓋值是正整數時印「來自環境覆蓋」 |
| 說明補寫 | C1 | `_BtProcs` 註解補一句平行各份不適用群組收尾 |
| 計劃字面 | X1、X2、X3、T4 | 條款與預期值表跟實作一致 |
| 結果檔讀驗自寫 | C2 | 修補代理 grep 確認有沒有同功能的既有讀驗函式:有就改用;沒有就在 `_choice_shard_read_result` 說明寫明為何自寫 |

## 先查世界

PRIOR-ART:測試抓不住改壞——每個條件要能單獨翻動結果,業界標準是 MC/DC(每個條件都要證明能獨立影響判斷結果;DO-178C Level A 強制)(https://en.wikipedia.org/wiki/Modified_condition/decision_coverage 、https://shemesh.larc.nasa.gov/fm/papers/Hayhurst-2001-tm210876-MCDC.pdf )。採:新寫判斷式逐條件改壞,不只補被點名那條。
方向:對 — 問題不在「逐點補斷言」這個形狀錯,而是只修被點名的那處;同類連兩輪有 major,改成整族掃(本分支新判斷式逐條件改壞),這正是 MC/DC 的獨立條件要求(上兩個來源)。
PRIOR-ART:測試對自己送訊號——pytest-forked/pytest-isolate 把每支測試放進 fork 出來的子程序,程序死掉只算該測試失敗、不拖垮整個測試行程(https://pypi.org/project/pytest-forked/ 、https://github.com/gilfree/pytest-isolate )。採:本 repo 零依賴,不引外掛,照同一形狀自己另開 Python 子程序。
方向:對 — 隔離到子程序是同類工具的通行做法(上兩個來源);r1 只修一支,這輪整族掃 `os.kill(os.getpid()` 與 `os.kill(_os_mod.getpid()` 全部出處。
PRIOR-ART:監看父程序——`os.getppid()` 在父程序死後回報接手者(多半是 1),啟動時才記會錯過「啟動前就死」;常見做法是由父程序把自己的 pid 交給子程序比對(https://docs.python.org/3/library/os.html#os.getppid )。採。
PRIOR-ART:其餘組(提示文字、說明、計劃字面)是本 repo 內部對齊,沒有外部做法可借。
