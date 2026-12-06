# code-取git路徑只去一個換行 r2 收貨紀錄

範圍:2263c81cf3dd06ac7193bdebff9a31fd11610c0a..511b8c08e4752c0c843e7617d54c94c727000778(凍結 r2-snapshot.patch,排除卷證目錄與兩本帳的追加列,sha256 969ca8cb579efa6a19414a0ff319364d94b5d980f8627ac254fb310fa8b0a492,972 行)。修補鏡頭:r2-repair.patch(c551ee01→511b8c08 全部差異)、審用 r2-repair-review.patch(236 行)、來源 r2-repair-binding.json(ancestry rc1:修後是 amend 出的提交)。修正關卡 r1 全部通過(r1-fixcheck.txt,225 秒;第一次因 G1 category=other 沒寫 note 擋下,補 note 後重跑)。tier standard:正確性-sonnet(載體)+ 架構對齊-sonnet,兩席全新、未讀 r1 卷證。外家席未派,結論為單家族視角。

派工鏡頭:同 r1,快取沒命中,沿用 r1 手算的固定席全文(範圍終點 c551ee01;r1 修補只動測試與筆記,固定席節點不變)。

收貨檢查:兩份報告由逐字稿原樣存;report-normalize 都已正規化;quote-check 正確性席 2/2、架構對齊席 1/1 錨定;refcheck 全部 ok。席位未動 repo:git reflog -3 只有編排者自己的 amend。正確性席回報它跑變異時在系統暫存目錄留下約 13 個紅測試現場、分不出跟別的會談的,沒刪——編排者也分不出,沒刪(見迴圈收尾回報)。

## 重現表

| id | 席 | 原報 | 重現 | 處置 |
|---|---|---|---|---|
| 正1 | 正確性-sonnet | minor(F1) | HIT:守衛對 scripts/scenario_probe.py 點出 712、745 兩處(r1-repro.txt 末行);筆記 WHY 行寫「唯一例外是 _git_out」不成立 | 折入(筆記) |
| 正2 | 正確性-sonnet | minor(F2) | HIT:目錄名 sh 加換行的 repo,掛鉤取根兩行 cd 失敗、走不到閘(r2-repro.txt) | 折入(筆記+追蹤議題) |
| 架1 | 架構對齊-sonnet | minor(A1) | HIT:_wt_changed_nofilter 同函式內切片去尾與 removesuffix 並存(refcheck ok) | 放行 |

重現不到(refuted):無。

## 先查世界

- 組 G3(正1:筆記把例外說成唯一):文件不一致,不涉機制;照程式實況改寫(列出守衛掃描範圍外的已知取用點),無需外部做法。PRIOR-ART:無(純文件更正)。
- 組 G4(正2:shell 命令替換吃結尾換行):PRIOR-ART:查「shell command substitution strips trailing newlines preserve workaround」。bash 維護者說明這是 Bourne shell 以來、POSIX 規定的行為,通行繞法是命令替換內加哨兵字再去掉(https://lists.gnu.org/archive/html/bug-bash/2021-01/msg00273.html ,https://lists.gnu.org/archive/html/help-bash/2021-06/msg00000.html );bash 另有預設關閉的 shopt 討論中(https://go.mail-archive.com/bug-bash@gnu.org/msg34731.html )。不採本輪改碼:shell 掛鉤在本議題範圍外、改它要動推送前閘本身並重簽錨點;把修法(哨兵寫法)寫進新開議題的〈什麼條件算修好〉,帶 REVISIT:2027-03-31。

## 出處清單

- G3:Systems/lumos-cli-lifecycle 的 WHY 行(「唯一例外」→ 列出守衛只掃的範圍與三個已知沒統一處);Issues/取git路徑去尾寫法剩餘不一致〈進度〉「守衛看不到的」那條(補 scenario_probe.py 與 shell 掛鉤後果)。_git_line docstring 只講 scripts/lumos 範圍、Systems/改檔前推播 那行只講 impact-hook,不用改。
- G4:新開 Issues/shell掛鉤取git根吃掉結尾換行(pre-push、pre-commit 開頭取根兩行;其他 shell 掛鉤同寫法的一起列進修好條件)。

## 行為案例

- 本輪只改筆記,沒有程式或測試改動;repair 以 lumos lint 兩篇筆記 0 問題、新議題 lint 0 問題為準。preserve:程式未動,r2 兩席已在 511b8c08 跑過 -k git_path_strip_guard、hooks_git_root、sibling_worktree_common、nofilter_verbatim 全綠。

## 放行理由

- 架1:同一個逐字複本函式裡切片去尾與 removesuffix 語意相同,兩份複本同步改、逐字守衛綠;只是同檔寫法不統一,不是結構問題。改切片那兩行要兩份一起動、不換行為,不先改。

## 歸因

- 正1、正2:席位以基準 2263c81c 與修後 511b8c08 兩版對照,相關行逐字相同,有證據屬原有漏查,非 r1 修補造成。
- 架1:那一行在 r1 修前提交 c551ee01 已存在(r2-repair-review.patch 沒動 check-graph-sync.py 與 scripts/lumos),非 r1 修補造成。
- regression-set:none(本輪三條全數完成歸因,無修復回歸)。
