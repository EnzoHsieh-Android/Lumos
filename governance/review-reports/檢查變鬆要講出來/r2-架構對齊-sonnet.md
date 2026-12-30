severity: major

## 四問

**問 1:分層與依賴方向。大致對齊,推送總結那條回報路徑不對齊(F1)。**
1. 旋鈕讀法沿用既有的單一讀取函式,對齊。file: `scripts/lumos:97922`
2. 收工掛鉤寫本機帳仍只經 `_hookevent.py`,講話的共用段放 `_hookshared.py`,標記目錄沿用 `_cache_dir_under_home`,對齊。file: `scripts/hooks/claude/_hookshared.py:27`、`scripts/hooks/claude/_hookevent.py:49`
3. 用 `systemMessage` 給人看已有先例,對齊。file: `scripts/hooks/claude/deploy-verify-hook.py:2343`
4. 測試執行器載入主程式讀同一份邏輯,是既有做法,對齊。file: `scripts/test_lumos.py:490`
5. 推送時點名放在規格閘那一步,另一條路 `cmd_codeloop_choice_only` 也叫同一支,跟測試專用設定的點名同一處,對齊。file: `scripts/lumos:121598`

**問 2:命名與錯誤處理。對齊,欄位形狀有一條小不一致(F2)。**
1. 閘事件經 `_gate_event_or_warn`,本機帳靠 `_GOV_LOCAL_PAIRS` 分流,新閘名要進 `_KNOWN_GATES`,跟鄰居一樣。file: `scripts/lumos:2018`、`scripts/lumos:3143`
2. 單次略過登記表由名單改成對照表,跟 `_ENV_TEST_ONLY` 用對照表的寫法一致。file: `scripts/lumos:3267`
3. 掛鉤帳加 `off`、兩個讀者一起認,延用 `KINDS`。file: `scripts/hooks/claude/_hookevent.py:37`

**問 3:第二種做法。有一條(F1)。**
1. ⚠ 交編排者:S1、S7 寫「用靜態檢查守」,沒講是擴充既有的語法樹掃描 `_ckd_env_scan`,還是另寫一支。材料的 PRIOR-ART 只承諾擴充登記表。實作時應擴充這支,另寫一支就是第二種做法。file: `scripts/lumos_tests/test_choice_checked.py:71`
2. ⚠ 交編排者:`LUMOS_SKIP_LINT_NEW` 現在由主程式讀,掛鉤只看回傳的 `status == "off"`。材料寫兩支掛鉤「走到讀開關的地方」就講,但寫法檢查最前面的讀取點沒有這個變數。材料沒定掛鉤是自己讀環境,還是沿用主程式回傳的結果。file: `scripts/lumos:56383`、`scripts/hooks/claude/stop-lint-hook.py:521`
3. S7 的單一讀取函式已經存在(`_in_ci`),對齊。file: `scripts/lumos:228`

**問 4:落點。對齊。**
1. `lands_in` 七篇都是既有筆記,內容各有對應,不需要另開。
2. 推送彙總現寫在 `bound-tests-gate` 與 `pitfalls-code-loop`,設定登記表的守衛寫在 `測試執行器`,旋鈕寫在 `retrieval-ranking`,三者都在清單裡。

## F1
severity: major
blocking: 是
引句:「推送掛鉤把這次推送記結果的那個檔的位置傳給子程序(新的內部變數)。」
file: `scripts/lumos:121943`、`scripts/hooks/pre-push:821`、`scripts/hooks/pre-push:157`
1. 既有做法是子程序在輸出印 `LUMOS-BLOCKS:<種類>`,掛鉤解析後自己呼叫 `pp_record_block` 寫檔。主程式的說明寫明這行是「掛鉤唯一的機讀通道」。
2. 擋下檔目前只由掛鉤的 `pp_record_block`、`pp_record_gate` 寫,主程式的 `push-summary` 只讀。
3. 材料改成掛鉤傳檔案路徑、子程序直接寫入。這是第二條回報通道,同一個檔也變成 bash 與 Python 兩邊各寫。
4. 材料在審計修正紀錄只比較了「傳結果檔」與「事後查帳」,沒有比較既有的輸出行做法。
5. 沿用既有做法的方式:略過生效時印一行機讀輸出,掛鉤解析後記錄。規格閘那段輸出已經用 `tee` 留底並由掛鉤搜字(`scripts/hooks/pre-push:735`)。其他直接串流輸出的閘要比照留底。
6. 若直接輸出那幾道閘做不到留底,材料要寫明原因,並讓寫檔成為唯一的新通道規則,由編排者裁。

## F2
severity: minor
blocking: 否
引句:「略過真的生效的那一點,寫一行 `loosened`、閘名、略過的項目與設定名。」
file: `scripts/lumos:99270`、`scripts/lumos:99273`、`scripts/hooks/pre-push:168`
1. 擋下檔現有格式固定四欄:狀態、閘名、ref、一句話。狀態只認三個詞,讀者會丟掉其他形狀的行。
2. 材料列的是狀態、閘名、項目、設定名,沒有 ref 欄,第三、四欄的意思跟現有不同。
3. 掛鉤的註解寫明句子只在主程式一處。新行應保留四欄,第三欄仍放 ref,第四欄放項目的代號,中文名由主程式查表。

## 檢查與清理
1. 我只讀了凍結材料、專案原始碼與筆記目錄,沒讀審查目錄裡的其他檔,沒跑任何測試,也沒帶 `LUMOS_SKIP_*`。
2. 有一次指令因含被擋的詞遭席位守門擋下,之後改用讀檔工具。
3. 我沒有建立自己那一層臨時目錄,所以沒有東西要刪。

result: 架構對齊審查完成,最高等級 major:推送總結另開「傳檔案路徑讓子程序直接寫」的回報通道,跟既有的 LUMOS-BLOCKS 輸出行做法不一致;另有一條欄位格式小不一致。

不對齊共 2 條,其中 major 1 條
