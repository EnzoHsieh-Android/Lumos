**結論:沒有找到合併後才會壞掉的問題。** 沒有 critical 或 major,只有一條 minor,而且只影響排哪一隊。

## minor:A 的新測試不在耗時表裡,會被排進「短」隊

- **位置:** `scripts/test_lumos.py` 的 `_queue_lane`(B),碰上 `scripts/lumos_tests/test_ios_e2e.py`(A)。
- **程式:**
  ```
  med = _st.median(table.values())   # 表裡沒有的(剛寫的測試)用中位數
  return q.SHORT if sum(table.get(n, med) for n in names) <= q.SHORT_SECS else q.LONG
  ```
- **觸發:** A 的 26 支 iOS 測試在 `governance/test-durations.json` 裡一支都沒有,每支都按中位數 4.45 秒估。`-k t_ios_e2e_gate` 這 5 支估 22.2 秒,低於 30 秒門檻,照程式會排短隊。
- **實測:** 這 5 支 57 項全過,整條指令花 84 秒,單支最慢 32.5 秒。當時負載約 40,閒的時候會快一些。
- **後果:** 長的測試佔住兩個短名額之一,別的短測試可能多等。不會漏跑,也不會誤判。
- **未驗:** 實際進了哪一隊是照程式推的,因為沒等到隊就不會留紀錄。
- **處理:** B 本來就寫明「估錯只影響排哪一隊」,耗時表刷新後會自己好,不必為此擋下。`-k ios_e2e` 全部 26 支估 116 秒,會正確排長隊。

## 五項各看了什麼

**1. 領名額前就計時、重複領而互等、`LUMOS_PUSH_QUEUE_HELD`:沒事。**
- A 對 `scripts/hooks/pre-push` 只改 4 行(註解與訊息文字)。掛鉤照舊先 `pp_queue` 再 `export LUMOS_PUSH_QUEUE_HELD=1`,之後才跑各道檢查。
- `ios-e2e-run.sh` 全文看過。它只叫 `macrobench --check-config`、`android-e2e select` 和 `android-e2e judge`,不領名額,也不跑綁定測試。`android-e2e-run.sh` 只多了平台檢查。
- `code-loop check` 裡,`_codeloop_e2e_step` 排在 `_bound_tests_check`(會領名額的那步)之前,並在自己內部做完判定。排隊不會吃到端到端驗收的時間預算。

**2. 同名函式、簽名或回傳值改變:沒事。**
- 我用語法樹比了分岔前、A、合併結果三版。`scripts/lumos` 裡 A 改 71 個頂層名稱、B 改 13 個,交集是空的。
- `push_queue.py` 與 `test_lumos.py` 只有 B 改過。
- 兩邊唯一的互相引用是 A 改過的 `main` 呼叫 B 改過的 `cmd_bound_tests`,參數沒有變。
- `ruff --select F821,F811 scripts/lumos` 通過。

**3. A 的新測試在 B 的規則下:沒漏跑,也沒讀到真環境設定。**
- `_load_suite_parts` 照檔名掃整個 `lumos_tests/`,iOS 測試檔收得到。
- `_isolate_environment` 會清掉 `_LUMOS_INPROC`,所以 `_ie_err` 用的主程式是隔離後重載的。
- `_ie_env` 把模擬器鎖目錄指到臨時目錄。它繼承到的 `HELD=1` 只會讓裡層不再排隊。
- 排過隊的重新啟動發生在隔離與挑測試之前,跟測試內容無關。
- 我實跑的只有上面那 5 支;排隊後重新啟動這條路沒有實跑。

**4. 兩邊的鎖交叉等待:沒看到這種路徑。**
- A 的裝置鎖(`take_lock`)拿不到就直接 `die`,不會等;持有期間也不領測試名額。
- 查證紀錄鎖(`_e2e_record_update` 裡的 `_vault_write_lock`)只包住讀、改、寫,裡面不跑測試。
- B 的名額鎖持有期間不會去拿 A 的任何一把鎖。

**5. 說明文字矛盾:沒有找到。**
- A 的 `ios-e2e.md` 和 `lumos-android-evidence/SKILL.md` 沒提排隊或推送時限。
- B 寫的「雲端、消費專案都不排」跟 A 的消費專案流程不衝突。

## 其他

- 測試只跑了一次 `python3.14 scripts/test_lumos.py -k t_ios_e2e_gate`,沒帶任何 `LUMOS_SKIP_*`。
- repo 沒有改動。`git status` 只有開工前就在的那兩個未追蹤帳本檔。
- 臨時比對腳本留著沒刪:`/tmp/lumos-seat-work/code-本機測試共用名額/merge/fn.py`。
