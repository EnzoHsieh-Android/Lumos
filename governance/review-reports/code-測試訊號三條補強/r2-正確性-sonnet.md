severity: clean

我逐段讀完整份修補差異,沒有找到值得提的 finding。沒有任何一條需要附「歸因」。

## 已驗主張的證據

我跑了 test-guard 的測試,另寫了一支探針腳本(臨時檔已刪)。探針從 `scripts/test_lumos.py` 載入 `_tqn_fn` 與 `_tqn_hits`,對修後版本(目前工作樹的 `scripts/lumos`)餵 19 支真實寫法的 Kotlin 測試。這些案例只跑了修後版本。修前 worktree 沒開,所以「修前結果」欄都是未判定,正向主張也沒有 before/after 對照。

**1. 成對的 onSuccess/onFailure 改看右大括號後緊接的呼叫**
- claim:區塊裡夾了別的回呼,成對仍然認得,不誤報。
- input:`result.onSuccess { logger?.also { println(it) }; assertEquals(1, it) }.onFailure { assertTrue(it is IOException) }`
- expected:不報。
- case_source:`scripts/test_lumos.py` 的 `n7b`,另加我的探針 `pair_reversed`、`pair_with_string_brace`、`pair_twin_same_name_after`。
- before:未判定。
- after:`t_tq_guard_conditional_assert` 為 61 passed;探針的 `pair_reversed`、`pair_with_string_brace`、`pair_twin_same_name_after` 都不報。
- comparison:只有修後證據,無法證明修補造成差異。

**2. 不成對的情形仍然報出**
- claim:`onFailure` 那邊沒有斷言、或夾了別的呼叫,都不算成對,斷言照樣在條件裡。
- input:`r.onSuccess { assertEquals(1, it) }.onFailure(::println)`
- expected:報 `tq/conditional-assert`。
- case_source:`y21`、`y22`、`y24`(作者的測試),加我的探針 `pair_with_arg`、`pair_other_chain_gap`。
- before:未判定。
- after:這幾筆都報。
- comparison:只有修後證據,無法證明修補造成差異。

**3. ifPresent 認尾隨大括號**
- claim:`opt.ifPresent { assertEquals(1, it) }` 要報,而 `ifPresentOrElse(` 不誤判。
- case_source:`y23`,加我的探針 `ifPresentBrace_java_style`、`ifPresentOrElse`。
- before:未判定(修前正則只認 `(`,這是看程式碼推的,沒實跑)。
- after:前者報、後者不報。
- comparison:只有修後證據,無法證明修補造成差異。

**4. 文件接線測試改用 `_kt_template_sections` 切段**
- claim:圍欄裡的 `###` 標題不算小節。
- case_source:新增的「歸類小節只出現在 T4 的程式碼圍欄裡也要報」改壞案例。
- before:未判定。
- after:`t_test_signal_docs_wired` 為 31 passed。
- comparison:只有修後證據,無法證明修補造成差異。

**5. 其他相鄰測試**

下列測試修後都綠:
- `t_csharp_t5_concurrency_shape` 13 passed
- `t_csharp_t4_recon_shape` 38 passed
- `t_tq_guard_cli_contract` 99 passed(`_TG_LIMITS` 與標準「抓不到」逐字同步,新改的 ifPresent、ifPresentOrElse 兩句也在內)
- `t_tq_guard_new_rules` 37 passed
- `t_tq_guard_rb_chain` 3 passed

**6. 反例小節拿掉後沒有殘留引用**

我 grep 了全 repo,沒有文件還指向被拿掉的「只看最終狀態(反例)」小節。只剩驗證紀錄裡那兩處,是刻意保留的歷史證據。

## 三問

1. **原問題的修復效果有何行為證據?** 修後案例集(`y19`–`y24`、`n7b`、探針)行為符合設計。修前對照沒跑,屬未判定。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
   - 正常路徑:成對的寫法(onSuccess/onFailure 順序相反、字串裡有大括號)、`if (a) r shouldBe 1 else r shouldBe 2`、Turbine 的 `test { }`、`assertSoftly` 都不誤報。
   - 錯誤路徑:`collect` 只含斷言、`if` 沒有最後的 else、`ifPresent { }` 都照報。
   - 相鄰呼叫路徑:`runTest` 包 `if` 照報,字串裡的 `ifPresent` 不誤判。
   - 一點觀察:Turbine 的 `test { }` 不在區塊清單裡,斷言全在裡面也不報。這是少報的方向,`_TG_LIMITS` 的天花板寫法已經涵蓋,不算新洞。
3. **新發現的同一案例在修前、修後各是什麼結果?** 沒有新發現,不適用。

## 未驗範圍

- 修前版本的行為沒有實跑對照(沒開 before worktree)。
- C# T5 的「拿掉鎖連跑 8 次全紅」與 Kotlin 範本實跑結果,我沒有重跑 dotnet 和 Gradle,只看到驗證紀錄與文件宣稱。
- 大輸入效能:我沒另外量,只看到既有的 large_input 測試在 `t_tq_guard_new_rules` 裡通過。

## 補充

- **manifest**:`manifest.json` 我沒開。證據包寫 pitfalls 層 0 筆、棧別題 0 題,所以沒有需要判的題目。
- **圖譜鏡頭**:派工詞說這次沒附固定席節點,不用自己補算,我就沒逐節點判。
- **minor 級小事,不成 finding**:`skills/lumos-project-notes/reference.md` 第 528 行開頭仍寫「用同步起跑(barrier)讓請求同時撞進關鍵段」。同一條後半已經交代 `TaskCompletionSource` 不保證全部到齊、交錯靠暫停點,所以文意沒有互相矛盾,照做也不會做出錯的操作。

最高嚴重度:clean
