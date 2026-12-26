severity: minor

**逐問答**

1. **位置、命名、還原方式。** `_sit_s2_put` 放在 `test_089_codeloop_check.py:1359`、緊鄰 `_sit_s2_try`。`_sit_waive_box` 與 `_sit_waive_check` 放在 `test_090_kt_situation.py:283-300`、緊鄰 `_sit_gov_events`。命名沿用 `_sit_` 開頭,我沒找到同功能的既有輔助函式。還原方式與重複造資料的問題見下面第 1、3、4 條。

2. **沙盒只抄入口,驗到的範圍有沒有變窄。** 沒看到。使用者是 `test_022_runner_default.py` 的 1092–1426 行一帶,以及 `test_088_push_queue.py:1603`,它們只跑假測試。我用語法樹查入口引用、但定義在分檔裡的名字,有三個:
   - `_SIT_FROZEN_CATALOG`,起步時會用到,已補空值。
   - `_cli_inproc`,只在 `run_inproc` 裡用。
   - `_ppc_sigint_default`,只在 `_run_body_in_child` 裡用。

   後兩個是給測試呼叫的工具,假測試不呼叫。沙盒沒有 `lumos_tests/` 資料夾,`_load_suite_parts` 會直接跳過(`test_lumos.py:1010-1017`)。

3. **拆成三支後的斷言對照(舊版一支,新版 `test_090_kt_situation.py:283-360`)。** 沒有掉的,也沒有實質變弱的。
   - 「不擋」原本看 `--json` 那次的 rc,現在看人讀輸出那次的 rc。
   - 提醒內容、帳本欄位、去重、放行指令、放行紀錄、放行後印 ⚠ 這幾條都原樣保留。
   - 「缺段照擋」原本看 JSON 輸出,現在看人讀輸出,條件相同。
   - 放行檔壞掉那段改在全新專案跑,前面沒有有效放行。原版也是整個覆寫成壞內容,所以驗的是同一件事。

4. **筆記與綁定。** `棧別提問表態閘.md` 改綁的三處對得上新的測試分工。對不上的見第 5、6 條。

5. **第二種做法。** 只讀入口原文有先例(`test_cloud_run.py:880`),不算新做法。需要收的是第 2、3 條。

我沒有跑任何測試,以上都是讀程式得出的;也沒有建臨時目錄。`python-idioms` skill 被席位掛鉤擋下,沒讀到。

**發現**

**1. 時間上限的還原沒有包在 try/finally 裡**
severity: minor
blocking: 否
引句:「(m.E2E_RECORD_SCAN_SEC, ns["_E2E_RECORD_SCAN_SEC"]), ns["_inner_budget"] = secs, budget」
佐證 file: `scripts/lumos_tests/test_016_android_e2e.py:2101`
同檔換掉常數或函式的地方都用 `try/finally` 還原(例如 2124、2275 行起的 `_confirm_tty`),這裡是在 `with` 區塊後面直接指回去。`m` 由 `_load_lumos()` 每次新載、`ns` 是本地字典,所以不會漏到別的測試,只是寫法不一致。建議包成 `try/finally`,或用 `mock.patch`。

**2. `_suite_text` 的說明仍寫「複製執行器進沙盒的測試都用它」**
severity: minor
blocking: 否
引句:「src = (Path(GRAPHCTL).resolve().parent / "test_lumos.py").read_text(encoding="utf-8")」
佐證 file: `scripts/test_lumos.py:426`
`_fan_box` 現在刻意不用 `_suite_text()`,入口的說明就跟程式對不上了。下一個人照說明改回去,忙碌時的誤紅會再出現。建議把那句改成「需要整套原文時才用;沙盒只跑假測試的只抄入口」。

**3. 空型錄的沙盒墊片另寫了一份**
severity: minor
blocking: 否
引句:「執行器起步時會寫這份小表;原本住在測試分檔裡」
佐證 file: `scripts/lumos_tests/test_142_secgap_diff.py:468`
鄰居已有內容完全相同、用途也相同的 `_TS_STUB`。分檔共用命名空間,`_FAN_EXTRA` 可以直接接上它,或兩邊改用同一個名字,免得入口多依賴一個名字時要改兩處。

**4. 壞放行檔那支把共用的造資料段又抄了一遍**
severity: minor
blocking: 否
引句:「def t_kt_situation_waive_unreadable():」
佐證 file: `scripts/lumos_tests/test_090_kt_situation.py:348-355`
`segs`、`wrong`、`main19` 三行跟 `_sit_waive_box`(283-290 行)逐字相同。型錄或樣本行號一改要改兩處。建議抽出只造資料、不跑 check 的小函式給兩邊用,這樣也不會多付一次十幾秒的 check。

**5. 新的 PITFALL 綁的測試守不住它寫的修法**
severity: minor
blocking: 否
引句:「[修法:沙盒只抄執行器本體;驗份數那段先把時間上限放寬」
佐證 file: `docs/lumos-toolchain-knowledge/Systems/測試執行器.md:48`
綁定只有 `t_runner_default_fanout_interrupt`。把沙盒改回抄整份,它在閒的電腦上照樣綠;紀錄掃描與拆測試那兩項也沒有對應的測試。建議改用 `[防回歸:]` 照實寫沒有機械守衛,並依鐵則 4 附一條回頭條件。也可以在 `_fan_box` 加一條沙盒執行器大小的前置斷言。

**6. 問題單的「五次以上」跟它自己的量測數字對不上**
severity: minor
blocking: 否
引句:「測試:一支測試不要呼叫它五次以上,照主題拆開」
佐證 file: `docs/lumos-toolchain-knowledge/Issues/代碼審檢查指令每次要開近兩百個子程序.md:33`
同篇寫一次 14 到 18 秒,五次是 70 到 90 秒,離 180 秒上限還遠;第 15 行的摘要也寫「五次以上就會貼著 180 秒上限」。舊的那支跑了約 8 次 check,耗時表記 130 秒。建議改成約十次,或寫明是高負載下的估計。

共 6 條。
