severity: major

## R1 時窗在套觀測式那一步被砍掉時，存活被記成「平台組沒進準備」，不是「時間不夠」
severity: major
blocking: 是
file: `scripts/lumos:30496`（`_InfectPrep._apply`）、`scripts/lumos:83093`（`_infect_run` 的補記迴圈）

失敗場景：新樹是冷的，原樹對照組那一次編譯（①）可以吃掉大半時窗。假設它花 550 秒，時窗剩 50 秒，低於 60 秒的下限。接著 `_apply` 呼叫 `comp.apply_compile(units, keep=True)`，進去先看 `self.cap() is None`，於是回傳 `(None, {}, later)`，`ranges` 是空的。

`_apply` 隨後用 `live = [g for g in units if g in ranges]` 算出空清單，`if not live: return set()` 在 `_compile_why(got)` 之前就返回了，沒有任何存活被回報。第二次重編（`got2`）走同樣的路。

`_infect_run` 結尾把沒回報的一律補成 `("unobserved", "平台組沒進準備", [])`。帳上和畫面就寫成「沒有觀測(平台組沒進準備)」，會誤導人去修環境。

這違反計劃驗收條款 S6。條款原文是「當某次編譯或合併呼叫被時窗餘額砍掉，應記時間不夠」和「跑到一半時窗餘額不到 60 秒，還沒輪到的應記時間不夠」。

`_CHOICE_INFECT_WHY` 把兩個原因都歸在「時間與環境」，所以 RETIRE-IF 的分母沒變。但存活清單、choice-points 和 gov 的原因分佈都會失真。

`_compile_why` 裡「沒跑 → 時間不夠」那條分支在第一次和第二次 `apply_compile` 上是死碼。只有 `_solo` 裡的 `apply_compile` 會讓它生效。

測試也抓不到：`t_choice_infect_window` 只測了 ① 被砍（`compile_secs: 100`、時窗 90）的情況，沒測 ① 剛好吃掉時窗、②不開跑的情況。

重現：用 `test_lumos.py` 自帶的 `_cki_prep` 和假執行器，兩個觀測項、時窗 600、`compile_secs` 設 550。

```
python3.14 -I exp1.py
550 {} [('compile', 600.0)] True 550.0
541 {} [('compile', 600.0)] True 541.0
100 {...unreached x2...} [('compile', 600.0), ('compile', 500.0), ('test', 400.0)] True 200.0
```

550 和 541 秒時，`on_result` 一次都沒被叫，結果是空字典。到 `_infect_run` 的補記迴圈，這兩個存活就被標成「平台組沒進準備」。

建議改法：在 `_apply` 裡，每次 `apply_compile` 回來後先判 `got is None`，直接 `fail(list(units), "時間不夠")` 並回傳 `set()`。第二次用 `rest` 同樣處理。`_InfectPrep.put` 對同一定位只收第一筆，所以和 `later` 先記的重疊原因不會衝突。另補一條測試：①耗時 550 秒、時窗 600，斷言兩個存活都是 `("unobserved", "時間不夠", [])`。

引句:「        got, ranges, later = comp.apply_compile(units, keep=True)
+        fail(later, "跟其他觀測重疊")
+        live = [g for g in units if g in ranges]
+        if not live:
+            return set()
+        why = self._compile_why(got)」

## 資源鏡頭逐項結論（未發現問題）

**1. 結束路徑都有收掉**
- 我另用假執行器實驗：合併呼叫期間訊號到來，`_call` 丟 `_KillHalt`，finally 的 `comp.release()` 還原了被套著的觀測式，樹內容等於原文。
- `keep=True` 編綠後的那組由 `_run` 的 `finally: comp.release()` 統一還原，只留一組，不會疊。
- 若 `release()` 內丟 `_KillPrepAbort` 而蓋掉 `_KillHalt`，`prep.interrupted` 旗標仍在，`_infect_guard` 回頭看 `st.got or prep.interrupted` 一樣判中斷。
- 隔離樹、暫存資料夾和 `lumos-infect.txt` 都由既有的 `_isolated_worktree` finally 收（`worktree remove --force`、`rmtree`、`prune`），一般例外也走這條。
- 觀測呼叫的簽章處理器和判殺掉那段（`kr.run()`）的處理器不會巢狀，`kr.run()` 的 `with` 已先離開。
- 對 pitfalls 的 `[資源]` 五條逐條判：
  - `scripts/lumos:30121`、`30141`、`30170`：都是 `with open(...)`，而且是從舊 `_KillCompile` 原樣搬進核心，誤報。
  - `scripts/lumos:30639`：`open(path, "w", encoding="utf-8").close()`，立即關，誤報。
  - `scripts/lumos:30652`：`with open(...)`，誤報。
- 讀觀測檔前有 `getsize > 8MB` 的檢查，上限有效。
- manifest 的 `[py 效能檢核]` 五題多半不適用：沒有 async；N+1 和 pandas 題無對應；`_render_gov_choice_infect` 是 O(3n)。

**2. 時窗封頂**
- 每次編譯和合併呼叫的上限都取 `window_left()`，餘額不到 60 秒就不開跑。時窗是 `min(剩餘總時限, 600)`，各平台組共用同一個 deadline。
- 最壞編譯次數是 ① 一次、② 一次、單獨確認最多 8 次、重編一次，合計 11 次，加上合併呼叫最多 6 次，全部受時窗餘額限制。`_solo` 的嫌疑超過 8 個時整組直接記「觀測式編不過」，不逐個編。
- 不是缺陷，只是邊界：`infect_secs` 還含 `git worktree add`、樹的拆除和 `_infect_head_moved`（最多兩次各 30 秒），這些不在時窗檢查裡。`_CHOICE_INFECT_GRACE_SECS` 在正式碼裡只出現在定義那一行，只有測試用到。
- 照這個條件，S6「不超過上限加寬限」的保證在冷 Android 樹上不一定成立。我拿不出會讓判斷出錯的具體場景，所以只記觀察、不列 finding。

**3. 多開一棵冷樹的成本**
- 第一次編譯在冷樹上，這是 `guard-kill` 的 ★DEBT★「冷build成本」，計劃第 112 行已承認，且「時間不夠」整類不進 RETIRE-IF 分母。
- 判殺掉那棵樹是先收掉才開觀測這棵，同時間只有一棵，不是並存。
- 預設總時限 1800 秒下觀測常拿不到時間，計劃第 115 行已寫明。

**4. 熱迴圈**
- `_choice_node_info` 每個候選做一次 `b.find`。在 5.6MB 的測試檔上，每次約 0.95ms。每行只在挑中時才求值，成本可忽略。
- 觀測式每次求值要 `putIfAbsent` 一次（JDK 17 上走無鎖快路徑）、`Any()` 分配一次，另有兩個 try。我沒有 Kotlin 編譯器，沒法量實際耗時，所以沒有 finding。

## 圖譜鏡頭（`lumos impact --diff 4797d025..966aaaf7`，固定席 44 + top 8）
這次派工詞沒附「這次新增的殘留」段，所以沒有逐條必答的項目。我只就資源面對得上的固定席回答。

- `Systems/guard-kill`
  - ★INVARIANT★ rc 優先序：觀測那次 `cmd_guard_kill` 帶 `prep_only` 且丟棄回傳碼，不影響 `t_guard_kill_rc_precedence` 的語意。
  - ★INVARIANT★ `--json` 純度：觀測呼叫 `as_json=False`，輸出收進 `StringIO`，不碰這條。
  - ★DEBT★ 冷build成本：這次的觀測是它的新增呼叫點，已在計劃和 Systems 筆記承認，不另立。
- `lumos-cli-lifecycle`、`bound-tests-gate`、`測試假綠形態`、`design-loop`、`規格閘`、`pitfalls-code-loop` 等其餘固定席：這次 diff 沒有動到資源、程序或暫存的行為，我沒有發現衝突。
- 計劃 `Projects/選擇點存活分得開的輸入_計劃` 第 43 行時窗條款，和上面 R1 的行為不一致，R1 已涵蓋。

最嚴重 severity:major;blocking 共 1 條
