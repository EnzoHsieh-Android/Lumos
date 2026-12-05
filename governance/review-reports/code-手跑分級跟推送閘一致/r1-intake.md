# code-手跑分級跟推送閘一致 r1 收貨紀錄

- 範圍:2263c81cf3dd06ac7193bdebff9a31fd11610c0a..2140b54734818fa10fb50d0fd44b7af3e19d2cd3;凍結材料 r1-snapshot.patch(338 行,sha256 30bea54e425b2ef2b33b0faeb30e7e60f2a1168428827be79a2012732694c6c4)
- 席位:正確性-sonnet(單reviewer,帶角色卡)、架構對齊-sonnet;外家否決照預設不派——收斂結論是「單家族視角下」
- 機械前置:lint-new rc0(clean);無適用的棧別檢核題(表態空)
- 收貨核對:兩份報告 quote-check 全錨定、refcheck 全 ok、正規化格式通過(正確性席最後一行總結原含 severity 字樣,退回該席改寫總結行、其餘一字未改);兩席回報只在自己的臨時目錄動 git,工作樹 reflog 收貨時仍停在 2140b5473

## 發現與處置

| id | 席 | 原報 | 處置 | 一句 |
|---|---|---|---|---|
| F1 | 正確性-sonnet | major | 折入 | 新增告警閘設 warn/off(或 LUMOS_SKIP_LINT_NEW=1)時,命中手跑不再升 high,提示卻說「由新增告警閘另外判」 |
| F2 | 正確性-sonnet | major | 折入 | 測試只用 {LINT_FILES},只認一種佔位的改壞測試照綠 |
| F3 | 正確性-sonnet | minor | 折入 | 對不齊時 lint_not_in_tier 含舊債,提示數字誤導 |
| F4 | 正確性-sonnet | minor | 折入 | 議題〈什麼條件算修好〉還是待辦語氣 |
| A1 | 架構對齊-sonnet | minor | 折入 | 新測試直接 subprocess 呼叫 CLI,沒用既有 run() 輔助函式 |

## 編排者重現表

| id | 結果 | 怎麼重現 |
|---|---|---|
| F1 | HIT | 臨時 repo 宣告帶 {LINT_FILES},.lumos/config.json 設 gate warn/off,修前版本人讀提示三種模式都印「另外判」(r1-repro.txt〈修前〉) |
| F2 | HIT | 現行碼標記處改成 _lint_gate_covers(cmd, kind="list"),補上逗號佔位案例後 ③ 四條斷言紅(r1-repro.txt〈改壞驗證〉);補案例前席位實測 12 passed 照綠 |
| F3 | HIT | 同一 repo 加一個未追蹤檔,修前提示印「檢查工具報的 3 條」,新增的只有 1 條 |
| F4 | HIT | 讀議題筆記原文,〈什麼條件算修好〉仍寫「先查清兩者分級輸入差在哪」 |
| A1 | HIT | 鄰居 t_pitfalls_lint_gets_the_changed_files 用 run(root, "pitfalls", …, "--repo", str(root), "--json") |

## 判讀(觀察與判準分開驗)

- **F1**:觀察成立(提示對 warn/off 說謊);判準不採。席位建議「有佔位且閘是 block 才不算進分級」,那會讓 warn/off 的專案手跑 high、推送前 check(依 d7 帶 --no-lint,本來就看不到任何檢查工具命中)standard——正是這個議題要消掉的不一致,而且推送閘的行為不會因此多擋任何東西(要不要代碼審由 check 的分級定)。warn 的專案推送時閘仍會提醒;off 與環境變數是專案或人明示關掉。所以折法是提示照閘的實際模式講(block 另外判、warn 只提醒不擋、off/環境變數沒人判),並把「warn/off 的專案這種命中手跑也不再升 high」寫進 WHY 與議題的代價。
- **F2**:成立,補 ③ 逗號佔位案例;改壞只認 {LINT_FILES} 時 ③ 翻紅。
- **F3**:成立,對不齊(filtered=false)時提示加一句「這個數含改到的檔裡原有的告警」,測試讓假工具同時報第 1 行(原有)與第 2 行(新增),對齊斷 1 條、對不齊斷 2 條並斷提示字樣。
- **F4**:成立,改寫成已達成的條件與測試名。
- **A1**:鄰居混用(席位自己數到另外 14 處直接呼叫),但最近的同區鄰居用 run();改成 run(root, …, "--repo", str(root)),js() 解析沿用鄰居 next(… startswith("{")) 的寫法。

## 先查世界

- PRIOR-ART:F1 提示與閘模式——reviewdog 把報告層級(-level、filter-mode)與退出碼(-fail-level,預設 none=永遠 0)分成兩個旋鈕;所以「命中列出來」與「誰會擋」本來就分屬兩件事,提示要照擋的那個旋鈕的實際值講,不能固定說會擋。採用:提示讀新增告警閘的實際模式。來源 https://redirect.github.com/reviewdog/action-eslint/pull/224 、https://github.com/marketplace/actions/run-mypy-with-reviewdog
- PRIOR-ART:F2 兩種佔位各一案——Stryker 的 LogicalOperator 變異(a || b 換 a && b)與條件移除變異要求每個運算元各有一個只靠它成立的輸入;_lint_gate_covers 的 any 是 has_list or has_csv,只測其中一邊等於另一邊沒人守。採用:逗號佔位獨立一案,並實際跑「只認 list」的改壞。來源 https://stryker-mutator.io/docs/mutation-testing-elements/supported-mutators/ 、https://www.wikipedia.org/wiki/Program_mutation
- F3、F4、A1:文字與測試寫法對齊,沒有外部做法可借;F3 沿用本檔既有 filtered=false 標記的語意(同函式「對不齊時發現照樣列出來」那段註解)。

## 出處清單(同族一次掃完)

- 「新帶進的告警由新增告警閘另外擋/判」的說法:scripts/lumos `_pitfall_diff_collect` 註解(講的是 d7 的分工,不是提示,維持)、`_pitfall_diff_mode` 提示行(改成新輔助函式 `_pitfall_lint_not_in_tier_line`)、Systems/pitfalls-code-loop 新 WHY 的正文與 [因:](改成照模式講、閘設 block 才擋)、議題〈進度〉與〈代價〉(改)。
- 讀閘模式的既有寫法:`_lint_new_verdict` 用 `_lint_new_config(repo_root)["mode"]` 與 `LUMOS_SKIP_LINT_NEW == "1"`,新輔助函式照抄同兩個判準,不另立一套。
- 佔位辨認:只走 `_lint_gate_covers`(沒新增判法)。

## 修後驗證

- `python3.14 scripts/test_lumos.py -k t_tier_lint_only_matches_codeloop_check`:21 passed;修前版本 4 條紅(F1、F3 的斷言);只認 {LINT_FILES} 的改壞 4 條紅(③)。原始輸出 r1-repro.txt。
- `-k pitfalls_lint` 27 passed、`-k pitfalls_tier` 24 passed。
- 新輔助函式每個分支各有案例:block(①②③)、warn、off、環境變數、對不齊;`env or off` 兩個運算元分開測。
- 保留行為:沒帶佔位的宣告對齊時照舊升 high(④,修前修後都綠)。
