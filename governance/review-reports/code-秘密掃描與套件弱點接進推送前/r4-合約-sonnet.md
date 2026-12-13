severity: major

這輪我審了修補差異,也讀了完整分支改動中和修補相關的部分。找到一個會讓測試翻紅的 major。其餘我驗過的部分都成立,每一項的證據附在後面。

### C1 新測試 t_secret_scan_untooled_refs_free 一個案例就要約 190 秒,超過測試執行器每案 180 秒的上限,而且沒登記放寬
severity: major
blocking: 是
引句:「for i in range(100):
        rc, out = _ss_run(root, *_ss_push(root, ref=f"refs/tags/t{i}", tip="main", state=st), helper=helper)」
位置:`scripts/test_lumos.py:188219`。執行器的放寬表 `TIMEOUT_OVERRIDE` 在 `scripts/test_lumos.py:50325`,裡面沒有這支測試。

這支測試逐一啟動 100 次 lumos 程序,每次都要讀設定、算範圍、數提交,所以耗時是固定的。它是第 4 輪修補新增的(修前 28822d5 的測試檔裡 `untooled_refs_free` 是 0 筆)。

重現(在 b873ec7 的乾淨複本裡,機器負載約 11):
- `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_secret_scan_untooled_refs_free`
  - 跑了兩次,輸出都是 `✗ TIMEOUT t_secret_scan_untooled_refs_free: 超過 180s 未結束`、`0 passed, 1 failed`。
- 把上限關掉:`LUMOS_TEST_TIMEOUT=0 …`
  - 輸出是 `189.0s  t_secret_scan_untooled_refs_free  (餘裕 0x)`、`4 passed, 0 failed`。使用者態加系統態合計約 176 秒,耗的是 CPU,不是在等負載。

斷言本身是對的,錯在執行器把它砍掉。依 `scripts/test_lumos.py:50325` 附近的註解,CI 機器比本機慢約一倍,所以這支在 CI 和全套裡一定紅。計劃筆記的實測也一致:300 個 tag 共 886 秒,中位數每個 ref 2.46 秒,100 個就約 250 秒。

這條守的是 S101,也就是 r3 乙組要擋的錯(沒東西要掃的 tag 被判沒掃)。它的測試目前跑不完,所以這個必要行為沒有可用的回歸守衛。

建議:登記 `TIMEOUT_OVERRIDE`,或把 ref 數降下來。把 `budget_sec` 設小、ref 數降到約 15 個,仍能讓實際秒數超過 budget,前置斷言一樣成立。

歸因:有證據的修復回歸。修前測試檔沒有這支(grep 0 筆),修後在上述指令下一定超時。

### 三個問題的答案

1. **原問題的修復效果有什麼行為證據?** 我把 7 組中我挑的那些各改壞一次,對應的測試都翻紅。改壞前先清了 `__pycache__`。

| 改壞的位置 | 翻紅的測試 | 失敗內容 |
|---|---|---|
| G1:補掃候選加回字面預篩 | `multiline_real_generic_key`、`multiline_real_k8s_secret` | 都由擋變成「乾淨」(rc=0) |
| G2:`_ss_scan` 一開頭就記時間 | `tool_refs_share_budget` | 沒東西要掃的 ref 動了已用秒數 |
| G2:把預算檢查提到範圍計算之前 | `tool_refs_share_budget` | 第四個 ref 被擋(rc=1) |
| G2:刪掉 `avail <= 0` 判斷 | `tool_refs_share_budget` | 邊界案例翻紅 |
| G2:`_ss_spent` 沒走到時回 1.0 | `tool_refs_share_budget`、`tool_state_edges` | |
| G2:`_ss_git_gone` 標成逾時 | `too_long_not_timeout` | |
| G2:`_ss_git_gone` 永遠講超過上限 | `too_long_not_timeout` | |
| G4:`>=` 改成 `>` | `spans_index_edges` | 2 條斷言 |
| G5:近名一律出聲 | `config_key_hint` | 7 條斷言 |
| G5:不轉小寫 | `config_key_hint` | 2 條斷言 |
| G6:拿掉萬用字元判斷 | `remote_name_glob` | `o*` 回 rc=0「沒有要掃的」,`o?`、`o[x]`、`o\x` 各一條也紅 |
| G7:判重改回清單 | `group_many_commits` | 4 萬筆 14.3 秒 |
| G7:不去重 | `group_many_commits` | |

   - 修後各組測試實跑全綠:`scope_timeout_is_timeout` 9、`too_long_not_timeout` 9、`config_key_hint` 16、`count_git_fail` 6、`tool_refs_share_budget` 8、`group_many_commits` 4、`remote_name_glob` 6。
   - `untooled_refs_free` 例外,見 C1。

2. **修補處的正常、錯誤與相鄰路徑是否仍成立?**
   - 正常路徑:真 gitleaks 8.30.1 在臨時 repo 裡對假 GitHub 權杖擋下,rc=1。
   - 擋下訊息教的 `lumos lint-waive secret:<指紋> --rule … --file … --note "…"` 把理由填好後真的跑得通。重掃變成 `秘密掃描:乾淨`,並印出「AI 放的還沒人看過」的提醒。
     - 理由少於 10 個字會被擋,訊息裡 `<為什麼放行>` 這個占位字本身沒提到這條下限,屬措辭問題。
   - 相鄰路徑:`ctx["avail"]` 只在叫工具之後才會被讀到。逾時只從叫工具之後的路徑拋出,修補去掉了數提交、算範圍的逾時標記,沒有 `KeyError` 路徑。
   - `_ss_late` 現在不接受 `None`。我檢查了正式呼叫端,每個呼叫端都帶了截止時間。測試裡傳 `None` 的那一處,會先在「讀檔逾時」那條分支拋出,碰不到 `_ss_late`。
   - `_ss_cfg_hint` 的新判準只差一個字,所以 `secretScans`、`budget` 這類差兩個字以上的鍵不會出聲。這是 r3 的取捨(`unrelated` 鍵不出聲),我沒有把它當缺陷。

3. **新發現在修前、修後各是什麼結果?** 只有 C1。修前沒有這支測試,所以沒有結果可比;修後一定超時。

### 其他鏡頭

- **鏡頭 2(pitfalls 清單):** 命中 7 筆 `pitfalls-builtin`,全是「檔案 handle 有沒有 with/確定 close」。其中 6 筆在 `scripts/lumos` 的 `_ss_*` 範圍,逐一讀過都有 `with open(...)`,屬誤報。另 1 筆在 47599 行,與這次改動無關。其餘 4313 筆是 `lint:ruff` 對全檔的既有告警,與這次改動無關。
- **鏡頭 3(圖譜):** 派工詞的「這次新增的殘留」段寫「算不出來」,我也沒有翻 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`。這一輪沒有逐條答殘留問答有沒有換編號或改字重問。判定「不影響」的依據只有:修補差異沒動 `scripts/hooks/pre-push`,也沒動 bound-tests-gate 的綁定測試機制。
- **鏡頭 4(合約與圖譜):**
  - 計劃 S101、S102、S110、S121 到 S126 與程式一致。
  - `Systems/secret-scan.md` 和計劃「判定順序」「時間」的描述與現在的程式一致。
  - 技能文件 `skills/csharp-idioms/security-scans.md` 只多了一句補掃與鍵名換行接值的說明。
  - 未驗範圍:`lint-waivers.json` 裡新增 3 條 C901 放行,舊鍵是否殘留、`secret-scan.md` 寫的「放行清單多 7 條」現在是幾條,我沒有查證,不報 finding。
- **殘留的測試現場:** 我的實驗都在 `--shared` 複本裡跑,測試的帳本只寫進複本。真 repo 的工作目錄我沒動。複本和暫存已用編排者給的字面指令刪掉。

severity: major
