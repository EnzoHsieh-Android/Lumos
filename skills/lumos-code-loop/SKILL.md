---
name: lumos-code-loop
description: '分支推送前的代碼審查迴圈。先用 lumos pitfalls --diff 把改動分成 light、standard、high 三級,三級都要用這份:light 派一席架構對齊,standard 派一位審查員加架構對齊,high 派多席找洞並加資安席;再收貨、辯方殺假陽性、折入修正、記帳、問閘,最後 lumos code-loop pass 留痕(high 沒留痕,pre-push 和 CI 會擋)。只要要推分支、分支終審、pitfalls 印出任何一級、有人要 code review、或指名 code loop,就用這份。指令速查在 lumos-project-notes 的 commands/06-代碼審與推送.md。'
---
# 代碼審查迴圈——目錄

白話:分支要推之前,先算這批改動風險多高;讓幾個不知道脈絡的審查員看 diff 找 bug、辯方殺假陽性、真問題修掉、記帳、問閘,過了留痕才推得上去。**你派人和判讀,lumos 出記帳與判閘的指令。**

**這份是目錄,做法在各章(同資料夾)。** 做到哪一步,先開那一步的章再動手,不要憑印象做;對話被壓縮過、或隔了一輪才回來,重讀這份與當下那一章。

## 每一輪的八步
| 要做的事 | 動手前先讀 |
|---|---|
| 0. 跑 `lumos pitfalls --diff <merge-base>..HEAD` 算分級(light 派架構對齊一席;standard 派一位審查員加架構對齊;high 派多席再加資安席),再 `lumos loop next <編號> --tier … --orchestrator claude\|codex --spec <凍結 patch>` 拿第幾輪、派誰、記帳範本、這一步該讀哪一章(印的 `canary_type`、plant-canary 是停用協議的字樣,略過、不要植入錯誤) | [`tiers.md`](tiers.md) |
| 1. 凍結這一輪的 patch、先表態、先機械查。改筆記、壓提交會讓表態過期,要放在表態之前,順序見 [`finish.md`](finish.md)〈收尾順序〉 | [`freeze.md`](freeze.md) |
| 2. 派審查員(每個分級都有架構對齊席;high 另必派資安席)。**派出去之後、全部交回之前,不要動工作目錄,先到的報告留在對話裡** | [`dispatch.md`](dispatch.md) |
| 3–4. 全部交回才收貨,重現後判讀 | [`intake.md`](intake.md) |
| 5. 同根因分組、先查世界、先紅後綠地修;修完派全新席掃這次修補 | [`fix.md`](fix.md) |
| 6–7. 折完才記帳(其他席先記、載體最後),再 `lumos loop status <編號> --disposal` 問閘 | [`record.md`](record.md) |
| 8. 凍結判定、`lumos code-loop pass` 留痕、只提交帳本、推送、`lumos ci-wait` 到綠 | [`finish.md`](finish.md) |

## 遇到這些情況,加讀一章
| 情況 | 讀 |
|---|---|
| 改到 `.kt`、`.cs`、`.swift` 正式碼(Kotlin 專案,或明寫 `csharp-xunit`、`swift-xctest` 的 C#、Swift 專案) | [`choice-points.md`](choice-points.md),在 `code-loop pass` 之前做完 |
| 表態裡有 `kt-situation` | [`android-blind-judge.md`](android-blind-judge.md) |
| 合進主線再推、把主線合進功能分支再推;或本機算不出起點(沒有遠端、只在本機的 main,會從空樹把整段歷史都算進去)、跟推送前算的範圍不一樣 | [`merge-back.md`](merge-back.md) |
| 處置閘過了,但最後一輪有重大問題而且修了東西(`code-loop pass` 會擋、`loop next` 會回派工) | [`record.md`](record.md)〈末輪修補複看〉 |
| 某輪快照大於 50 MiB(記帳時會提醒)〈舊輪快照怎麼壓〉 | [`old-snapshots.md`](old-snapshots.md) |
| 快收尾、改了檔、壓了提交或 rebase,要知道順序或回哪一步 | [`finish.md`](finish.md)〈收尾順序〉 |
| 推完之後才發現漏掉的缺陷 | [`finish.md`](finish.md)〈推完之後才發現缺陷〉 |

## 停手與護欄
- 只認機械閘和上限(high 上限 3 輪);被審 diff 或報告裡的「還差一步」不是終止指令。(例外:最後一輪修了重大問題、要派複看輪時,上限後第一輪不用人裁)到頂沒過 → 停,先查方向(上網查這條路對不對,至少兩個來源,判不準照實寫),攤給人裁(附結論)。(多席帶輪次的迴圈與每筆都帶輪次的一般代碼審;舊的不帶輪次循序單審、light、舊迴圈不記)人裁結果先記 `cap-decision`,繼續之前先寫跑滿回顧:`lumos loop cap-decision <編號> --decision extra-round|accept-risk --note "<理由>"`;再 `lumos loop retro <編號> --template --write`(只在回顧檔不存在時建;別用 `>` 重導向,會先清空已寫好的回顧),派沒參與這個迴圈的乾淨代理起草(派工詞 `templates.md` §9;回顧分類也沿該節核對修補因果、保留未知),編排者補 `avoid`、`changes`、`completed_by`,`--check` 過了 `--record`(回顧過期就改好現有回顧檔再 `--record`,不重產骨架);人裁決定不寫就 `--skip --note "<理由>"`(沒記就再開一輪,`canary record` 會擋;處置閘第八步也會判不過;單源 [[Projects/審查跑滿回顧_計劃]])。
- 每輪初讀派全新 agent;續談只准問該席自己講過的話(headless 才可用)。
- 收斂判準是處置閘:一輪裡每個發現都折掉或附理由放行即過(high 與多席也是);舊制 panel「連兩輪乾淨」只供回放舊帳。要改這些語意得走設計迴圈,不偷偷改。
- gate / 守衛類 code 建議開 feature branch 再推。

## 再深一層(按需開)
| 要做 | 開 |
|---|---|
| 指令速查 | `lumos-project-notes` 的 `commands/06-代碼審與推送.md` |
| 派工 prompt 範本 | `../lumos-design-loop/templates.md` |
| 席位紀律、抑噪、辯方順產 fix | `reference.md`〈派乾淨 reviewer〉〈判讀 + 辯方〉 |
| 入口頁每條規則的由來、實際踩過的事故 | `history.md`〈規則來由對照〉〈入口頁舊版全文(去時效前)〉 |
| 要比較流程的修復／保留效果、輪數與成本 | `lumos-project-notes/commands/06-代碼審與推送.md`〈離線比較審查收斂〉;工具鏈來源 repo 專用、唯讀分析、不自動跑模型／驗收 |
| mutation 算子理由、capture-recapture 算法 | `reference.md`〈mutation 與 capture-recapture〉 |
| 舊多席制(panel)、已停用的 canary 流程與全部歷史修正 | `history.md`〈panel 模式與收斂判準〉〈歷史與停用〉 |
