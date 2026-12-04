severity: major
1. 放行小結讀的 `last_unseen` 是在判定流程的哪一步算的,spec 沒寫,而且手上用哪個範圍也沒定
severity: major
   blocking: 是(照字面實作,C# 專案新分支首推會多印「算不出來」,pitfalls 失敗時整行不印,正是這份計劃要消滅的靜默)
   spec 段落:範圍 4 第一點。
   問題:其他 `last_*` 各有專屬步驟,並各自處理提早離開的路徑。
   - `last_lint_new` 在 `_codeloop_lint_new_step` 設值。pitfalls 失敗時靠 `kg.lint_on_pf_fail(...)` 補跑,才不會漏掉。
   - 放行早退點有四處:
     - 取不到 HEAD:`scripts/lumos:86517`
     - merge-base == HEAD:`scripts/lumos:86524`
     - 無 merge-base:`scripts/lumos:86527`
     - 新分支首推換起點失敗:`scripts/lumos:86540`
   - 範圍會在 `scripts/lumos:86530-86541` 被改寫。新分支首推的 `raw_range` 起點是 40 個 0,`diff_range` 要到這段才換成真起點。
   重現 A:
   - 輸入:C# 專案新分支首推,實作者把共用判斷接在 `raw_range` 上。
   - 走到:`git diff --numstat -z 0000…..sha` 回 rc≠0,`_sc_changed_files` 回 `(None, "範圍 … 算不出來")`。
   - 壞在:每次新分支首推都印「提醒:沒看的檔算不出來」,真正的 `.cs` 計數永遠看不到。
   重現 B:
   - 輸入:pitfalls 取 tier 失敗(`scripts/lumos:86572-86574`),rc 0 放行。
   - 走到:`_fin(pf_fail)` 直接離開。
   - 壞在:新判斷若放在 3.6 之後,`last_unseen` 維持 None,`_cl_say_ok_extras` 什麼都不印。
   另外,「選擇點在推送判定裡的範圍」spec 只說「它拿到的推送範圍」。推送前選擇點那一道用的是 `_choice_push_range` 這類自己算的範圍,和 `diff_range` 未必同一個,spec 沒指名。S3「各自範圍算出的一致」因此沒有可對的基準。
   引句:「判定那一步(`_codeloop_guard_verdict`,手上有專案根與範圍)呼叫共用判斷,三道各用自己的範圍與口徑各算一次」
   file: `scripts/lumos:86517`、`scripts/lumos:86574`

2. 「同一種錯誤處理」與「不寫檔、不改帳」互相矛盾
severity: minor
   blocking: 否(只是兩處宣稱需要統一,不影響 rc)
   spec 段落:範圍 4 第一點,對照實務隱患「已排除:不可逆」與〈回退〉。
   問題:
   - `_codeloop_guard_verdict` 內既有的錯誤處理有兩種:
     - `_gate_failopen` → `_gate_event_or_warn`,會寫治理帳一筆 fail-open。見 `scripts/lumos:86429-86430` 的 lint-new 例外分支。
     - `last_arch` 的做法:只放一行文字、不寫帳。見 `scripts/lumos:86612`。
   - spec 沒說要照哪一種。
   - 照 `_gate_failopen` 實作,就違反 spec 自己的「不寫檔、不改帳」。
   - 照 `last_arch` 實作,就和 spec 所稱「既有判定式的同一種」的一般讀法不符。
   - S3 的測試只驗 rc 與印出的行,抓不到這個差異。
   引句:「整段包在既有判定式的同一種錯誤處理裡」
   引句:「已排除:不可逆:不寫檔、不改帳;還原步驟見〈回退〉」
   file: `scripts/lumos:86612`

3. 推送前掛鉤本身也是錨點檔,錨點簽章只在〈回退〉提到測試總檔,前進路徑完全沒寫
severity: minor
   blocking: 否(實作者推送時會被 anchor verify 擋下,很快發現,補一句即可)
   spec 段落:範圍 5、〈回退〉。
   問題:
   - `scripts/hooks/pre-push` 在 `ANCHOR_FILES`(`scripts/lumos:39544-39547`),`anchor verify` 還標為「永遠不可跳」(`scripts/lumos:39564-39568` 附近的註解)。
   - 抽具名變數會改這支檔的內容雜湊。測試總檔 `scripts/test_lumos.py` 也同樣在清單裡。
   - 〈回退〉只寫「重簽測試檔錨點」,漏了 pre-push。
   - 前進實作也沒有任何一步寫要 `anchor approve`(需使用者對話核可)。
   - 小改動閘的 `_sc_judge` 也會把 `scripts/hooks/` 底下的檔判成「碰到裁判檔」(`scripts/lumos:17241`),這份計劃沒提。
   引句:「改過測試總檔,所以要重簽測試檔錨點(`lumos anchor approve`,要使用者在對話裡核可)」
   file: `scripts/lumos:39544`

   抽變數會不會踩到其他讀 pre-push 的測試,已驗過:無實際衝突。
   - 現有測試逐字比對的是 `printf '%s' "$_cl_out" | grep -q "…"` 這種逃逸記帳字樣,見 `scripts/test_lumos.py:22709-22711`。
   - 放行轉印那行 `grep -E '提醒|受波及合約測試|表態閘|安全證據'` 在測試檔裡沒有任何逐字比對。
   - 掃描器 `_ppc_bash_logical_lines` 與 `_ppc_loose_quiet_writes`(`scripts/test_lumos.py:86727-86741`)只擋 here-doc 與帶 `\'` 的 `$'…'`。單引號裡含 `|` 的變數賦值不會踩到。

4. 測試檔判法兩道共用 `_nodehome_is_test`,與選擇點實際用的 `_choice_is_test` 不一致,而且刪掉舊的 `*Test.cs` 規則沒進〈不做〉
severity: minor
   blocking: 否(影響的只是計數偏差與提醒行內文)
   spec 段落:〈用詞〉測試檔判法、〈不做〉。
   問題:
   - 選擇點那道實際用 `_choice_is_test`。它在 `_nodehome_is_test` 之外,多認 `src/<…Test>` source set、`testing`、`test-utils` 資料夾(`scripts/lumos:80740-80752`)。spec 寫「同 `_choice_is_test` 的來源」,看不出是用函式還是只借版面。
   - 實測 `_nodehome_is_test("Svc/FooTest.cs")` 回 False,`FooTest.cs` 會被算成正式碼。
   - r1 稿原有的 `*Tests.cs`/`*Test.cs` 加規則被刪了。NUnit、MSTest 常見的 `FooTest.cs` 因此歸到正式碼,〈不做〉與〈天花板〉只寫了 `X.Tests/` 輔助檔這一種偏差。
   - 在 `testing/` 資料夾下的 `.cs` 檔,選擇點那道判成測試(不比對),本計劃的提醒卻判成正式碼並唸「沒看過」。
   引句:「沿用 `_nodehome_is_test`,版面取被讀版本的檔案清單(同 `_choice_is_test` 的來源);兩道檢查用同一套,不另加檔名規則。」
   file: `scripts/lumos:51655`、`scripts/lumos:80740`

5. 文件同步範圍只含一份手冊與 `_TG_LIMITS`,漏掉其他描述「選擇點只看 Kotlin」的手冊,各篇 lands_in 要寫什麼也沒有定義
severity: minor
   blocking: 否(過時宣稱是文件缺口,不影響執行)
   spec 段落:範圍 6、驗收條款 S6。
   問題:
   - `skills/lumos-code-loop/SKILL.md:16` 寫「改動選擇點(Kotlin 專案……)」,同一份手冊的 `commands/06` 之外沒被點名,S6 的 grep 也沒掃它。
   - 手冊 `06-代碼審與推送.md` 的 `test-guard --json` 沒有獨立一列,它只出現在新增告警閘那一列(第 25 行);「兩列」指哪兩列要靠猜。
   - 「lands_in 各篇補一行對應」沒說四篇各寫什麼。
   - 計劃寫成「共用判斷的家是 `Systems/pitfalls-code-loop`」,但這篇目前沒寫負責範圍(參考資料「沒寫負責範圍」)。
   - `Systems/bound-tests-gate` 是新加的,又是 `scripts/hooks/pre-push` 的家。這是它的 WHY(抽變數與轉印守衛的原因)與合約的承載處,spec 沒說要落哪一類行。
   - `_TG_LIMITS` 本身沒有任何測試釘住內容(`scripts/test_lumos.py` 裡的 `limitations` 檢查都是別的工具),S6 的 `[manual:]` 只在推送前 grep,讀不出語意。
   引句:「更新代碼審與推送手冊(`skills/lumos-project-notes/commands/06-代碼審與推送.md`)的 `choice-points`、`test-guard --json` 兩列」
   引句:「lands_in 各篇補一行對應。」
   file: `skills/lumos-code-loop/SKILL.md:16`

6. ⚠ 宣告讀的是工作目錄的設定檔,不是被推送版本
severity: minor
   blocking: 否(判不準,不夠具體,先記)
   spec 段落:〈用詞〉測試平台宣告。
   問題:
   - 同一份推送判定裡,選擇點的 `choice.skip_dirs` 刻意讀「範圍起點跟主線分叉點那一版」(見手冊 06 第 17 行)。
   - 這份計劃讀的是工作目錄的 `.lumos/config.json`。
   - pre-push 在別的 worktree 或舊 checkout 推另一個 ref 時,宣告與被推送版本可能不同。我沒有跑出具體失敗場景,所以標 ⚠。
   引句:「新判斷自己讀 `.lumos/config.json` 一次」
   file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:17`

7. `_sc_changed_files` 加逾時參數,對既有呼叫端的影響:已讀,無 finding
   - 現有呼叫端只有三處:
     - 小改動閘 `scripts/lumos:17278`,三個位置參數。
     - `_choice_push_files` `scripts/lumos:85439`,三個位置參數。
     - 新增的第三道。
   - 參數有預設值(不逾時)就完全不影響前兩處。
   - 目前函式只 catch `OSError`(`scripts/lumos:17155` 起),`subprocess.TimeoutExpired` 不在內。spec 靠共用判斷的「任何例外」兜住,兩個既有呼叫端不傳逾時就碰不到。
   - 建議實作時在 `_sc_changed_files` 內 catch `TimeoutExpired` 回 `(None, 原因)`。

8. `last_unseen` 與其他 `last_*` 的生命週期:已讀,無獨立 finding
   - 清空位置 `scripts/lumos:86490-86495`,放行小結用 `getattr(..., None)` 讀(`scripts/lumos:87494` 起),屬性不存在不會出錯。
   - 一致性的問題都在 finding 1:設值位置沒定,不是生命週期規則本身。

最嚴重 severity: major,blocking 共 1 條
