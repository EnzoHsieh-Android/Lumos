severity: major

## C1 判讀材料(`--redo` 或待複核)把已記的第 4 層與處置提示漏給盲判代理
severity: major
blocking: 是
file: `scripts/lumos:81027`(`_choice_infect_line` 的 `l4`)、`scripts/lumos:81052`(`_choice_infect_obs` 傳 `seg[0]`)、`scripts/lumos:83756-83760`(`_choice_layer_items_md` 用 `cmd=False` 取觀測行放進材料)

具體失敗場景:
- 輸入:某存活行已有第 4 層(建議等價)的判讀,再跑 `choice-layer --template --redo <檔>:<行>`。判讀依據變了而待複核的行也會走到同一處,因為 `_choice_layer_want` 會收 `pending` 的行。
- 路徑:`_choice_layer_items_md` 呼叫 `_choice_infect_obs(sc, segs, xs, cmd=False)`。`_choice_infect_obs` 把 `seg[0]` 傳進去,`seg[0]` 是已記的判讀狀態,內含 `layer`。`_choice_infect_line` 看到 `st.get("layer") == 4`,就在觀測行後面接 `_CHOICE_INFECT_L4`,也就是「觀測沒有反證等價…;放行前要寫得出為什麼沒有輸入能分開兩版」。
- 後果:這句進了盲判代理看的材料,等於告訴它上一次判成建議等價,還附了放行前的處置提示。它違反 `_choice_layer_item_md` docstring 寫的「不含任何已記的層、處置提示或放行理由」。它也違反本 diff 為 `cmd=False` 寫的註解「材料只放事實、不含處置提示」。

重現:我用 `test_lumos` 的 `_ckl_setup(3, {2: 4, 3: 4})` 加 `_cki_append(root, fp2, "same")`,再跑 `--template --diff main..HEAD --redo <loc2>`。材料裡出現:
`- 觀測:這次跑的測試求值到了這個運算式,…也可能真的等價;觀測沒有反證等價,但測試也沒給過分得開的輸入;放行前要寫得出為什麼沒有輸入能分開兩版`。
`"放行前" in t2.stdout` 為真(LEAK)。

現有測試抓不到:`t_choice_infect_hint_lines` 的材料那段只在沒有有效判讀時跑 `--template`,第 4 層的行不在材料裡。

建議改法:`_choice_infect_obs` 加參數 `with_state`。材料路徑(`cmd=False`)一律傳 `st=None`,或者 `_choice_infect_line` 在 `cmd=False` 時不附 `l4`。另補一條測試,對第 4 層的行跑 `--redo` 後斷言材料不含 `_CKI_L4` 任何一句。

引句:「材料只放事實、不含處置提示,t_choice_layer_template」

## C2 tests_sha 帶不明標記時,觀測被當成有效事實
severity: minor
blocking: 否
file: `scripts/lumos:81031`(`_choice_infect_line`)

具體失敗場景:守的測試所在檔查不完或找不到時,`_choice_tests_sha` 回傳的雜湊尾端帶 `?`(`_CHOICE_TESTS_UNKNOWN`)。寫入端的 infect 事件存下 `h?`,讀取端用同樣的名字集合算出同一個 `h?`。`ev.get("tests_sha") != tests_sha` 因此不成立,觀測被當成現行事實。測試檔內容若在這期間變了,過期判斷看不出來。

本 repo 的慣例是「帶不明標記一律當成變了」:`scripts/lumos:81965` 用 `_CHOICE_TESTS_UNKNOWN not in str(tests_sha)` 把關,`scripts/lumos:82367` 與 `scripts/lumos:84707` 也一樣。

重現:`_choice_infect_line({"new_sha":"n","tests_sha":"abcd?","infect":"same","infect_tests":[]}, "n", "abcd?", "A.kt:3", cmd=False)` 回傳 `('same', '觀測:這次跑的測試求值到了…')`,沒有被當成過期。

建議改法:`ev` 或現在算的 `tests_sha` 任一方含 `_CHOICE_TESTS_UNKNOWN` 就當過期。

引句:「elif ev.get("new_sha") != new_sha or tests_sha is None or ev.get("tests_sha") != tests_sha:」

## pitfalls manifest 判定
- 落在本 diff 變更行裡的只有 5 條「[資源] 檔案 handle」:`scripts/lumos:30121`、`30141`、`30170`、`30639`、`30652`。五處都是 `with open(...)`,或 `open(...).close()`(`_call_gate` 截空檔),全是誤報。
- 其餘約 3900 條 ruff 命中(複雜度、模糊字元、`datetime.now()`)都不在本次變更行上,屬既有帳。這次新增的函式在 manifest 裡沒有 C901 或行長命中。
- 內建題(事件迴圈、並行、外呼、記憶體):這份 diff 是單機同步 CLI。`_InfectPrep` 的併發類題目依派工詞判範圍外,標誤報。

## 本案特定鏡頭,逐條走過,沒找到錯
- **觀測式在合併呼叫期間一直套著、還原比對**:
  - `apply_compile(keep=True)` 只有「編綠且未逾時」才設 `stay`,不還原。
  - 編紅、逾時、`_KillHalt`、`_CHOICE_COMPILE_UNVERIFIED` 都走 `finally` 的 `restore`。
  - 套著期間只讀檔(`_present`)與跑合併呼叫,沒有任何寫檔。
  - `_run` 的 `finally: comp.release()` 比對內容等於原版,對不上丟 `_KillPrepAbort`,由 `run` 記「還原失敗」。
  - `_KillCompile` 改走 `_KillCompileCore` 後,`keep` 預設 False、`what` 訊息與舊版一致,行為不變。
- **觀測只收判成存活的行**:`p["verdict"]` 只在 `finish` 與依覆蓋判的存活那兩處設;`infect()` 只收 `done` 且 `verdict == survived` 的行,其他路徑 `p.get("verdict")` 為 None,被排除。
- **分批歸因只讀本批編號**:
  - `_call_gate` 每次呼叫前先刪再建觀測檔。
  - `_read` 的 `want` 只含本批 id,他批編號與不認得的行都略過。
  - `i1` 與 `i10` 不會混:`_present` 比的是帶結尾引號的 `"lumos.infect.R i1"`。
  - 重跑那次 `lane` 只剩沒紅的測試,infect_tests 記的是 `lane`。
- **結果合成與 tests_sha 比對**:寫入端 `str(self.tests_sha)` 與讀取端 `_choice_tests_sha(guard["tests"], blobs)` 同源,只有 C2 那個不明標記的洞。依覆蓋判的存活,choice-kill 事件帶 `cov:` 前綴,infect 事件不帶,讀側比的是不帶前綴那份。
- **`--no-infect` 只管那次**:`kr.infect_on` 是每次呼叫設的;`--no-infect` 不寫 infect 事件,舊事件留著,讀側靠 `new_sha` 與 `tests_sha` 判過期。`LUMOS_SKIP_CHOICE_INFECT` 只認 `1`。
- **邊界值建議**:我用實跑核了十四個輸入。Int 與 Long 界限、`1_000L`、`007`、負號字面值、`a.b`、`$B > $A` 樣板,結果都對,不對的一律回空字串。
- **eligibility**:`return`、`returnValue`、`b?.c`、`b::c`、`x ?: y`、跨平台組都判得對。
- **登記一致**:infect 這個新事件種類在三處都登記了:`_gov_choice_count_one`、`LOOP_NOT_CLOSE_EVENTS`、`_choice_ledger_aux`。`_GOV_FIELD_TYPES` 與 `cmd_gov` 白名單也補了欄位。

## 角色鏡頭
- be-api-compat:新旗標 `--no-infect`、新事件種類 `infect`、run 事件新增 `infect` 與 `infect_secs` 欄位,都是只增不改。新增參數(`cap`、`infect_out`、`xs`、`hints`、`infect`、`facts`)都有預設值,舊呼叫端與舊帳讀得懂。缺 `hints` 的舊規則包只是不印提示。判讀材料與存活清單多了行,但不影響既有欄位。沒有改名、刪欄位或改預設值。
- be-authz:這份 diff 沒有新增端點或授權路徑,不適用。寫檔都經 `_kill_target` 圍欄,觀測檔放在隔離樹的 scratch 目錄。路徑經 `_kotlin_str_lit` 跳脫引號、反斜線與 `$`。

## 圖譜鏡頭
這次沒附固定席節點(鏡頭計算超時),我也沒自己補算,所以不能逐條判。從 diff 看,沒有改到任何 `RULE:` 或 `★INVARIANT★` 合約行;唯一撞到既有宣稱的是 C1:判讀材料「不含已記的層與處置」。

未能驗證:觀測式的 Kotlin 語法,以及編譯與合併呼叫的實機行為。本機沒有 `kotlinc`,我只核了字串形狀。派工詞提到的 S10 人工驗收仍需要人跑。

我已刪除臨時目錄。

最嚴重 severity:major;blocking 共 1 條
