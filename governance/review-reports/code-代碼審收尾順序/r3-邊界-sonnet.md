severity: minor

審這一包測試檔(`/Users/enzo/harness/lumos-finish-order/governance/review-reports/code-代碼審收尾順序/r3-pack-tests.patch`,範圍 430c319ee..f3465047e)。在 `--shared` 副本簽出 f3465047e,用 `python3.14 scripts/test_lumos.py -k prepush_warns_checkout` 實跑一支,4 條全過。沒有 blocker 或 major。

### F1 develop-only repo 的本機預設範圍沒有測試守住
severity: minor
blocking: 否

file: `scripts/lumos:86721`
file: `scripts/lumos:73488`

引句:「對照改在分離 HEAD 上做(2026-12-04,Projects/代碼審收尾順序_計劃 範圍 1):簽出分支時本機預設範圍跟推送同一套,沒有主線就從空樹算、」

失敗場景(具體輸入與走到哪一行):
- 輸入是只有 `develop`、沒有 main/master、沒有遠端,簽出 `develop` 後跑不帶 `--diff` 的 `code-loop check`。
- 走到 `_codeloop_default_range`:branch=develop,`_push_range_start` 找不到主線,走 `_push_no_mainline`,舊值全零,回空樹。這就是作者自報的行為變化(原本放行,現在從空樹算)。
- 原本守這形狀的 `t_situation_rule_diff_flag` 對照改成分離 HEAD,簽出 develop 這一支沒了。
- 剩下 `t_codeloop_check_local_range_matches_push` ③只覆蓋 main 加無遠端、③b 是 SHA-256 的 main。
- 具體改壞:把「沒有主線的非 main 分支」改回 fail-open(起點 None),上面兩支測試都照綠。
- 程式在這形狀目前是對的,所以只是覆蓋缺口,不是行為錯誤。

重現:未能重現為紅(只看程式與測試對照,沒跑變異)。

歸因:未判定。修前 8ba106506 的行為沒有逐版跑,只從 diff 對照得知對照案例被改成分離 HEAD。

### 已驗與未驗

**三問答案:**
- ①原問題修復的行為證據:
  - 只讀並對照了測試與程式碼,另實跑 `prepush_warns_checkout_mismatch`(4 條綠)。
  - 其他新測試的造法與 `scripts/lumos` 的 `_push_range_start`、`_codeloop_default_range`、`_codeloop_local_push_old`、`_kt_sit_shift_evidence` 逐行對過,沒發現形狀不符。
  - 未逐支實跑:其餘 t_prepush_*、t_codeloop_check_*、t_kt_sit_*、t_blind_judge_* 與兩份手冊、修正關卡那幾支。
- ②修補處的正常、錯誤與相鄰呼叫路徑:
  - 掛鉤的 stdin 四欄形狀正確,包括刪除 ref 的 `(delete) 000… refs/heads/old <sha>` 和標籤。
  - 力推且遠端舊值本機找不到,由 S18 ② 守住:不問 `push-range`、照舊空樹。
  - 力推且本機找得到,由 S1 的合過主線守住。
  - SHA-256 空樹由 ③b 守住。
  - 證據行號落在材料第一行與最後一行、落在新段端點,由 ④c 守住。
  - 材料欄缺或壞、證據不在舊材料內,由 ① ②b 守住。
  - 一次推多個 ref 與分離 HEAD 推送沒有專屬測試。看掛鉤的逐 ref 迴圈,每圈重算 `_PP_BR`,沒有跨圈殘留;這點只靠讀碼確認。
- ③新發現的同一案例在修前、修後各是什麼結果:F1 修前未判定,理由見上。

**一個程式側的邊界,不算本包 finding:**
- 證據行號是 5000 位數字時,`_dispositions_split_path_line` 的 `int(line)` 會丟 `ValueError`(Python 3.14 的 4300 位上限)。
- 它在新函式 `_kt_sit_shift_evidence` 之前就丟,所以是原有漏查,不是這次回歸。
- 判定:minor 以下,不另列 finding。

**測試側小記:**
- S20 三支 `diag` 測試把目前行為(首推會重問)寫死成斷言;日後有人修掉那個行為,會讓測試紅。
- 這是作者自己標的 characterization,沒有具體壞法,不計 finding。

**未驗範圍:**
- 圖譜固定席沒有附上,我也沒有逐篇核對 `r2-impact.txt` 的八篇合約行。
- 這一包只動測試檔,沒有去碰那八篇的合約行;不影響只是依 diff 範圍判斷,不是逐條讀過合約。
- 沒有跑變異實驗。
- 沒有檢查防遞迴環境變數:包裝腳本只轉呼叫真的 `lumos`,看起來不會再叫掛鉤,但沒實證。

暫存目錄(`/tmp/lumos-seat-work/code-代碼審收尾順序/邊界-sonnet`)還沒刪,等編排者照約定那行 `rm -rf` 收。

總結:整份最高等級 minor
