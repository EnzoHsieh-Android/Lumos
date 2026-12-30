severity: minor

整合與知識同步席。指令參考的中英兩版跟程式的 `RUNS_PROJECT` 清單對得上。問題在筆記:兩句舊話沒改,三句話說得比程式多。

### 1. 審查收斂規則的驗收條款 S6 仍寫「lumos 起的子行程看不到 GIT_EXTERNAL_DIFF」,跟它自己綁的測試相反

severity: minor

blocking: 否

引句:「lumos 自己叫的 git 都吃得到(現況還多關了哪些、使用者的指令怎麼還原,見 [[Systems/hook信任邊界]])」

依據: file: `docs/lumos-toolchain-knowledge/Projects/審查收斂規則_計劃.md:73`

這次只改了同一篇的 WHY 行(上面的引句)。第 73 行的 S6 條款沒改,仍寫「lumos 起的子行程看不到 `GIT_EXTERNAL_DIFF`」。S6 的 `[test:]` 清單含 `t_pitfalls_ignores_git_external_diff_env`,而那支測試已改成斷言使用者的測試「看到他自己設的 GIT_EXTERNAL_DIFF」,我跑過是 7 passed。

結果是條款顯示有綠測試綁著,文字卻跟 d8 和必守條件①相反。回頭重讀那篇的 S31 同一句已經改了,這句漏掉。

照這句改程式,綁定測試會紅,所以不會悄悄弄壞,我判 minor。若嚴格套「跟合約衝突就算 major」,這條可以上調。修法是照 S31 的寫法改這半句。

歸因:有證據的原有漏查。對 `ce132715d`、`6ee44bb14`、`e90e8d661` 各跑 `git show <版>:<該檔> | grep -c '子行程看不到'` 這類比對,三版都是 1;分支上的舊行為改掉後,這句一直沒跟著改。

### 2. pitfalls 與代碼審那篇系統筆記仍寫「所有子行程繼承」

severity: minor

blocking: 否

引句:「lumos 自己叫的 git 都吃得到;入口那段見 [[Systems/lumos-cli-lifecycle]]」

依據: file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:77`

派工鏡頭、規格閘、lumos-cli-lifecycle 幾篇都把這句改掉了(引句是派工鏡頭的新寫法)。`pitfalls-code-loop.md` 第 77 行仍寫「main 開頭設 GIT_NO_REPLACE_OBJECTS,所有子行程繼承」。

現在使用者的測試走 `_git_user_env`,會拿掉這個變數。接手的人讀這篇會以為 bound-tests 跑的測試也不看替身物件。這篇是本次固定席節點,分支完全沒碰它。

歸因:有證據的原有漏查。`git show <版>:…/Systems/pitfalls-code-loop.md | grep -c 'GIT_NO_REPLACE_OBJECTS,所有子行程繼承'` 在上述三版都是 1。

### 3. 「鉤子的防護跟主程式入口關同一組」說過頭

severity: minor

blocking: 否

引句:「收工檢查用的共用 git 防護環境跟主程式入口關同一組」

依據: file: `scripts/hooks/claude/_hookshared.py:197`

`_harden_git_env` 只設 `GIT_CONFIG_PARAMETERS`、`GIT_OPTIONAL_LOCKS`、`GIT_PAGER`。它沒有設 `GIT_NO_REPLACE_OBJECTS`、`GIT_GRAFT_FILE`,也沒有拿掉 `GIT_DIFF_OPTS`、`GIT_EXTERNAL_DIFF`。在該檔 grep 這四個名字,結果是 0。

相同的只有 git 設定項那一組,`t_git_entry_env_hooks_same_items` 比的也只是這組(跑過,2 passed)。照這句,接手的人會以為鉤子自己叫的 git 也不看替身和嫁接歷史。`Systems/回合結束寫法檢查.md:36` 與 `Systems/hook信任邊界.md:35` 的「鉤子共用模組設同一組」應寫成「同一組 git 設定項(不含入口另設的那幾個環境變數)」。

歸因:有證據的修復回歸(這次修補新寫的句子)。`git show <版>:…/回合結束寫法檢查.md | grep -c '跟主程式入口關同一組'`:`6ee44bb14` 是 0,`e90e8d661` 是 1。

### 4. 記憶清掃筆記寫「只有抓遠端那一步還原成使用者的環境」,其實有兩處

severity: minor

blocking: 否

引句:「只有去遠端抓資料那一步還原成使用者的環境,因為它會叫起專案自己的掛鉤」

依據: file: `scripts/hooks/claude/memory-sweep.py:999`

第 232 行的 fetch 之外,第 999 行開看門子行程也用 `_USER_ENV`,理由是子行程自己會再設一次防護。同一批的測試 `t_git_entry_env_memory_sweep_says_when_not_run` 明寫「開場清掃用使用者環境的只有兩處」並斷言處數是 2,跑過是 3 passed。筆記跟自己綁的測試群打架。

歸因:有證據的原有漏查。`git show <版>:scripts/hooks/claude/memory-sweep.py | grep -n 'env=dict(_USER_ENV\|env=_USER_ENV'` 在 `6ee44bb14` 與 `e90e8d661` 都是 232、999 兩行。

### 5. 派工鏡頭筆記說凍結「是唯讀動作」,但它會寫 git 物件和快照檔

severity: minor

blocking: 否

引句:「凍結是唯讀動作,2026-12-28 起連暫存 index 都不建」

依據: file: `docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md:77`

同一行前半寫「spec-freeze 刻意落兩週後會被 gc 的懸空物件」。它寫 git 物件,`--out` 還會寫檔,所以不是唯讀。可改成「不動索引、分支與工作目錄裡的計劃」。

歸因:有證據的原有漏查(第一段就寫進來,不是這次修補)。同一比對在 `ce132715d` 是 0,`6ee44bb14` 與 `e90e8d661` 是 1。

## 修補鏡頭三問

**① 原問題的修復有什麼行為證據?** 在 `e90e8d661` 的副本上單支跑,全綠:

| 測試 | 結果 |
|---|---|
| `t_pitfalls_ignores_git_external_diff_env` | 7 passed |
| `t_git_entry_env_hooks_same_items` | 2 passed |
| `t_git_entry_env_memory_sweep_says_when_not_run` | 3 passed |
| `t_git_entry_env_home_check_index_untouched` | 3 passed |
| `t_git_entry_env_index_tree_same_as_git` | 23 passed |

**② 修補處的正常、錯誤與相鄰路徑還成立嗎?** 上表涵蓋「每支檔有家」的暫存區快照和開場清掃的錯誤路徑。其他呼叫路徑我沒跑,未判定。

**③ 同一案例修前、修後各是什麼結果?** 把 `e90e8d661` 的測試檔疊到 `6ee44bb14` 的程式上跑:
- `t_git_entry_env_memory_sweep_says_when_not_run`:1 passed、2 failed。
- `t_git_entry_env_home_check_index_untouched`:2 passed、1 failed。

兩支在修後都全綠。其餘修補項沒做修前對照,未判定。我建的副本和兩個紅測試暫存現場都已刪。

## 指令說明與公開文字

- **中英指令參考:** 兩版內容一致。各列 19 支指令,跟 `RUNS_PROJECT` 對得上。這是讀碼比對,沒跑 `t_git_entry_env_exceptions_are_fixed`。
- **體檢那行:** 講得出「擋了一部分、還缺什麼」。但看到它時 doctor 已經在那個資料夾跑完,也沒說可以改做什麼(例如重新 clone 一份)。這是可改進處,不列發現。
- **攻擊佈置方法:** 本包新增的筆記句子裡,我沒看到可照做的佈置步驟。前兩輪席報告照指示沒讀,不在此判斷內。
- **技能與其他文件:** 用派工詞列的關鍵詞搜 `skills/`、`docs/*.md`、README,沒找到要跟著改的說法。

## 固定席與 pitfalls 判定

- **lumos-cli-lifecycle:** re-inject 合約不受影響,筆記新舊句我沒找到打架。
- **lumos-cli-read、guard-kill、bound-tests-gate、測試假綠形態:** 搜尋排除、回傳碼、JSON 純度、綁定測試真跑這幾條合約,本包沒有改它們的說法。`guard kill` 與 `bound-tests` 已列入「會執行專案程式」清單。本席沒重跑這些合約測試。
- **pitfalls-code-loop:** 有一句舊話要改,見第 2 條。
- **記憶過期清掃:** 見第 4 條,程式行為本身有測試。
- **code-loop 守衛 main-direct 盲區:** 本包沒碰那條行為。
- **其餘超出上限只列名的節點:** 沒逐篇讀;關鍵詞搜尋只命中上面列的那幾處要改。
- **pitfalls 的開檔風險(`scripts/lumos` 98879 附近):** `index.lock` 用 `with open(..., "x")` 開,會關。其餘工具風格提醒不在本席鏡頭。

相關檔案(都在 `/Users/enzo/orca/workspaces/lumos-toolchain/git-entry-env/`):
- `docs/lumos-toolchain-knowledge/Projects/審查收斂規則_計劃.md`
- `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md`
- `docs/lumos-toolchain-knowledge/Systems/回合結束寫法檢查.md`
- `docs/lumos-toolchain-knowledge/Systems/hook信任邊界.md`
- `docs/lumos-toolchain-knowledge/Systems/記憶過期清掃.md`
- `docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md`
- `scripts/hooks/claude/_hookshared.py`
- `scripts/hooks/claude/memory-sweep.py`
