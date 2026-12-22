# 代碼審第二輪收貨紀錄

七席全數交回後才一次存進卷證(從逐字稿取最後一則回答)。資安、整合、架構對齊、通才四席的最後一行原本寫成「max severity: …」,機器當成第二行嚴重度宣告;退回各席只改那一行,原樣重交後重存。正確性、資安兩份另跑 `report-normalize --write`(只搬嚴重度宣告的位置)。

派工鏡頭這輪沒附上固定席筆記:席位看到的說明是「鏡頭計算超時」。整合席自己判了 Systems/bound-tests-gate 與 Systems/pitfalls-code-loop 兩篇,都沒被破壞;其他席沒有逐條必答的筆記。下一輪派工前一刻改在會談的主目錄暖快取。

## 重現表

| id | 引句來源 | 重現指令 | 結果 |
|---|---|---|---|
| t1 | 通才 #1 | 在臨時 clone 把掛鉤的 `-d MOC && ( -d Verification \|\| -d Systems )` 換成 `( -d Verification \|\| -d Systems )`,跑 `-k t_prepush_standalone_vault_runs_gates` | HIT(修補前的測試 5 passed、0 failed,改壞照綠);補三格後同一改壞 6 passed、2 failed |
| t2 | 通才 #2 | 同上,把 `for d in docs/*-knowledge docs/knowledge; do` 換成 `for d in docs/*-knowledge; do` | HIT(補格前照綠,席報告輸出);補格後 7 passed、1 failed |
| t3 | 通才 #3 | 同上,把 `if [[ "$ha_rc" -eq 0 && "$_ha_first" =~` 換成 `if [[ "$_ha_first" =~`,跑 `-k t_prepush_hook_api_mismatch_blocks` | HIT(補格前照綠,席報告輸出);補格後 13 passed、1 failed |
| w1 | 架構對齊 #1 | `grep -n '候選規則只在這裡一份' scripts/lumos` | HIT(`_vault_in` 說明句在) |
| c1 | 資安 #1 | 讀 `t_prepush_hook_api_flags_pinned`:只從掛鉤原文抽旗標算指紋,沒問真 lumos 認不認得 | HIT;補⑤後在臨時 clone 把 doctor 的 `--capped` 改名 → 4 passed、1 failed,改成隱藏旗標 → 3 passed、2 failed |
| q1 | 資源 #1(引句不在那一包差異裡) | `git show 47285af5…:scripts/hooks/pre-push \| grep -n '_ha_out="$("$PY" "$GRAPHCTL" hook-api 2>/dev/null)" \|\| ha_rc'` | HIT(第 386 行);耗時以席報告實測為準(每次約 1.1–1.3 秒) |
| q2 | 資源 #2(引句不在那一包差異裡) | `git show 47285af5…:scripts/lumos \| grep -n 'if st == "skipped" and w and w not in cur\[1\]:'`;再對兩萬行四欄擋下檔跑 `push-summary --count 0 --refs 20000` | HIT(第 87053 行);兩萬行原因句全不同 3.0 秒、全相同 1.2 秒 |
| n1 | 整合 #1 | `grep -n '代碼審判定的版本探測是讀檔找' Projects/推送前一次列出全部擋下原因_計劃.md` | HIT(第 154 行,沒有已拆註) |
| n2 | 整合 #2(引句在 Issue,不在那一包差異裡) | `grep -n 'push-summary` 失敗時的簡版彙總把 ref 名原樣印出' Issues/推送前收集第五輪放行的小缺口.md` | HIT(第 25 行) |

## 先查世界

- PRIOR-ART:測試缺口(判法的每一類輸入都要有一格)——等價分割與邊界值:每一類各挑代表,類與類的交界另外測;存活的變異體多半落在沒有任何一格碰到的邊界或分支。採用:知識庫判法的每個候選(docs/*-knowledge、docs/knowledge、根目錄型)與根目錄型的每個缺一半(只有 MOC/、只有 Systems/、只有 Verification/)各一格,並逐條用改壞驗翻紅。來源:https://www.st.cs.uni-saarland.de/edu/testingdebugging10/slides/24_SpecificationBasedTesting.pdf ;https://Www.Wikipedia.org/wiki/Program_mutation
- 方向:對 — 第一輪(九道閘各自跳過沒測試)與這一輪(判法缺一半沒測試)同屬「新判斷沒有逐類別的測試格」,兩輪都靠席位手動改壞抓到;做法不換形狀,改成修補時由編排者自己對新判斷逐條改壞(這輪已對三處判法各做,見重現表),來源同上兩個。
- PRIOR-ART:介面兩端各自改(lumos 拿掉掛鉤在用的旗標)——消費端驅動的合約測試(Pact 的提供端驗證):提供端每次建置都拿消費端實際用到的互動來驗,拿掉消費端在用的欄位就失敗。採用:從掛鉤原文抽出每支呼叫帶的旗標(消費端實際用到的),對真 lumos 每支子指令的 `--help` 用法段驗(提供端驗證)。不採用 Pact 本身(零依賴家規)。來源:https://docs.pact.io/implementation_guides/javascript/docs/provider ;https://playbook.microsoft.com/code-with-engineering/automated-testing/cdc-testing/
- 不加它的最小解為什麼不夠(c1 新增檢查):只靠「介面版本加一」的人工紀律,第一輪與這輪都證明同類紀律會漏;真 lumos 的 `--help` 已經存在,這格只是讀它,不加設定鍵或新指令。

## 去向

| id | 席報告原條 | 等級 | 去向 | 一句 |
|---|---|---|---|---|
| t1 | 通才 #1 | major | 折 | 根目錄判法測試補只有 Systems/、只有 Verification/ 兩格(要求 MOC/ 那半) |
| t2 | 通才 #2 | minor | 折 | 同一支測試補舊命名 docs/knowledge 一格 |
| t3 | 通才 #3 | minor | 折 | 握手測試補「格式對、離開碼 1」一格;刪掉只轉呼叫的別名函式 |
| w1 | 架構對齊 #1 | minor | 折 | `_vault_in` 說明句改成講三份照抄、改這裡要一起改、掛鉤那份由哪支測試守 |
| c1 | 資安 #1 | minor | 折 | 旗標釘住測試加⑤:掛鉤帶的每個旗標,真 lumos 的用法段都要列著 |
| n1 | 整合 #1 | minor | 折 | 舊計劃那句補「已拆」註 |
| n2 | 整合 #2 | minor | 折 | Issue 症狀那條劃掉、註明簡版彙總已拆 |
| q1 | 資源 #1 | minor | 放行 | 每次推送多約 2.3 秒是握手設計的已知代價,計劃〈範圍〉寫明不為共用多開 python;相對全套測試可忽略 |
| q2 | 資源 #2 | minor | 放行 | 原因句是寫死字串加離開碼、種類很少;實測兩萬行全不同也只 3.0 秒,實際推送只有幾個分支 |

架構對齊席另交「提交前掛鉤找知識庫只認一種位置」給編排者:這次改動前就存在、不在範圍內,不算這輪的發現。
