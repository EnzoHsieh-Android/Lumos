# r2 收貨紀錄(2026-12-26)

四席:正確性、邊界、整合、架構對齊。格式、引句、引用路徑三道過(整合席引的兩個路徑是消費專案才有的檔,本 repo 沒有,已另讀程式核對)。席位沒有動過 repo。

## 重現

| id | 重現 | 看到什麼 | 處置 |
|---|---|---|---|
| p1 | HIT | `_e2e_gate_fps` 對兩端都沒有 `e2e` 段的分支刻意不要求;計劃沒定義沒有段時算什麼 | 折:兩端都有段才比;主線換平台那一句拿掉(S23) |
| p2 | HIT | 臨時 repo:`git ls-tree HEAD -- Packages/Pay/Package.swift` 是空的,只有 `160000` 那筆 | 折:子模組自己算一個模組(S18) |
| p3 | HIT | 最外層 `results_dirs` 是 `lumos macrobench` 自己的設定 | 折:不擋最外層 |
| p4 | HIT | 推送路徑只呼叫 `_e2e_cfg_err`,不看最外層 | 折:最外層不擋之後這條路不存在;S3 補推送那條路一列 |
| q1 | HIT | 臨時 repo:`.gitmodules` 寫 `ignore = all`,差異清單是空的;加 `--ignore-submodules=none` 才有 | 折:明寫旗標(S15) |
| q2 | HIT | `_e2e_fingerprint` 要求 `app_dirs` 每項存在,所以那一項一定要拿掉;拿掉之後照計劃字面會擋 | 折:刪掉的檔另照分岔點的設定看(S19) |
| q3 | HIT | 計劃的順序沒寫對不到時往不往下退 | 折:不往下退(S9) |
| q4 | HIT | 同 p1 | 折:同 p1 |
| q5 | HIT | 計劃寫「寫了 `exclude` 就不提醒」,超過 10 個時其餘的看不到 | 折:只列最外層、沒包住的照樣提醒(S5) |
| q6 | HIT | 計劃寫逐檔列 10 支 | 折:分組列(S15) |
| w1 | HIT | `visual-record.sh` 沒有流程檔回 2;`_e2e_precheck` 不收沒提交的檔;設定檢查要求流程檔存在 | 折:〈第一次接入〉重排成七步 |
| w2 | HIT | `governance/spec-decisions/`、`governance/.gitignore` 都不在兩張清單 | 折:不認 lumos 的檔,接入時把三個資料夾寫進 `non_app_dirs` |
| w3 | HIT | 體檢那段的提醒句、站錯資料夾的預設字樣都寫死 | 折:加進〈範圍〉第 1 點 |
| w4 | HIT | 同 p1;`platform: android` 對沒寫 | 折:沒寫算 `android`(S23) |
| w5 | HIT | 搜到四處 | 折:改成四處 |
| w6 | HIT | `simulator` 收名字,不收序號 | 折:寫明三個鍵各對什麼(S3) |
| z1 | HIT | 鄰居的結果碼與清單鍵同名 | 折:`uncovered-file` |
| z2 | HIT | `_vendored_skip` 看內容指紋,計劃只看檔名 | 折:兩種都不用了,同 w2 |

## 先查世界

- 沒涵蓋的檔(連兩輪都有,這輪有 major)。PRIOR-ART:上一輪查過 Turborepo、Vercel、Nx;這一輪另查刪掉的專案怎麼算與「沒對到就全跑」的做法。Nx 刪檔或搬檔時當成全部受影響(https://itnext.io/deep-dive-into-nx-affected-b3c29c715d41);一篇選擇性建置的整理把「刪掉的專案設定」「在專案之間搬檔」列成選擇器必須自己定規矩的兩種情況(https://oneuptime.com/blog/post/2026-07-28-monorepo-only-affected-builds/view)。採用:列過的照分岔點的設定算,沒列過的照這次的規則擋。bazel-diff 與 Turborepo 怎麼處理刪掉的套件沒查到。
  方向:對 — 認不得就當有影響是 Turborepo 與 Vercel 的預設(https://github.com/vercel/turborepo/pull/7549 、https://community.vercel.com/t/skip-unaffected-projects-treats-all-non-workspace-changes-as-global-make-it-configurable/44061);這輪的洞都在「怎麼列出改到的檔」與「哪些算列過」,不在這個方向。
- 子模組差異。PRIOR-ART:git 說明文件寫明 `--ignore-submodules=none` 可以蓋過 `.gitmodules` 的設定(https://git-scm.com/docs/git-diff)。採用。
- 其餘是文字、步驟與既有判定順序,照程式現況改,沒有另外上網查。

## 折入後的鏡像核對

另派一個代理核對折入後的全文:18 條都有對應的字。它另外找到一句寫錯(主線先換平台、分支改了 Android 範圍的檔時,既有判定是照 Android 驗收走、不會叫人合主線),已照程式改正;其餘是缺的預期值列與依據列,已補。
