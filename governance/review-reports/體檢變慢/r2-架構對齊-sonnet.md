severity: minor

我只比對做法,沒跑測試。臨時目錄一開始就沒建,所以 `rm -rf /tmp/lumos-seat-work/體檢變慢/架構對齊-sonnet` 沒有東西可刪。

**1. 分層與依賴方向:對齊,已讀,無 finding。**
- 新函式都放在鄰居旁邊。
  - file: `scripts/lumos:16566` `_hay_has_def` 緊貼 `clause_bindings`。
  - file: `scripts/lumos:22971` `_door_map` 與 `_door_for_loop` 同位置。
  - file: `scripts/lumos:55611` `_ns_batch_diffs` 和 `_notelines_prefetch` 接在 `_ns_diff` 後面。
- 批次問 git 走既有的 `_ns_git`,再到 `_lens_git`。`_ns_git` 只多轉一個 `data=`(file: `scripts/lumos:55588`),沒有新增 git 包裝。
- 旗標組常數 `_NS_DIFF_ARGS` 疊在既有的 `_DIFF_PIN_HUNK_ARGS` 上(file: `scripts/lumos:55601`)。逐個問與批次問共用同一份,沒有第二份旗標。
- 依賴方向沒有反向或跨層:判讀端 `_hay_has_def` 只讀索引給的入口。

**2. 命名與錯誤處理:對齊,有 1 條 minor。**
- 失敗時回空值讓呼叫端退回,和 `_nodehome_cat_blobs` 同一種做法。
  - `_ns_batch_diffs` 在 git 失敗、編號不合、輸出形狀不對時回 None。
  - `_notelines_prefetch` 查不到就逐個問。
- 命名(`_ns_`、`_notelines_`、`_door_`)和同族一致。
- r1 的 a1(`index=` 同名卻一個收值、一個收函式)已改好:參數改叫 `get_index`(file: `scripts/lumos:16674`),和收現成表的 `index` 分開。
- 範圍 4 的 `doors=` 收已讀好的表,和 `_spec_gate_latest_records` 的 `index` 同方向,一致。
- 這一輪剩下的不一致見 a1。

**3. 第二種做法:無 finding。**
- r1 的 a2 已改好:名字集合由 `_platform_test_index` 自己建、掛成 `hay_for.def_names`,和 `methods_for.profile_of` 同一種寫法(擁有者是建構函式)。
  - file: `scripts/lumos:26707` `hay_for.def_names = def_names`。
  - file: `scripts/lumos:26727` `methods_for.profile_of` 是先例。
  - 判讀端 `_hay_has_def`(file: `scripts/lumos:16566`)只用 `getattr` 讀、不存。上一輪的消費端懶掛、`hit[0] is not hay` 失效判斷、`except AttributeError` 都沒了。
- 快取放在建構函式閉包內的 `dcache`,和同函式的 `hcache`、`lcache` 一樣。
- `_s5_box`、`_doors_box`、`_n_tree` 這種用空 list 當盒子、用到才建的寫法,在 `run_doctor` 單次呼叫內有先例:file: `scripts/lumos:29041` `warn_box = []`。計劃也寫了「單次呼叫內快取」,不算第二種做法。
- 批次問差異沿用既有的「一個 git 行程讀很多個物件」形狀,和 `_nodehome_cat_blobs` 同類。
- `_door_map` 自己讀審查帳,沒走 `_spec_gate_ledger_index`。這是舊 `_door_for_loop` 就有的寫法,只是搬出來。語意也不同:它只認帶門的留痕,而 `_spec_gate_latest_records` 取最後一筆 spec-gate 留痕。r1 已標為舊債,不重報。

**4. 落點:有 1 條 minor。**
- 規格閘:合理。它的 responsibility 涵蓋條款綁定、風險低放行與審查帳留痕、doctor S12/S14,`_hay_has_def`、`_clause_bindings_for`、`_door_map` 都在它的範圍內。
- check-n-recomputable:合理。範圍 2 是 doctor 裡 `lumos:count` 重算那一段,正是這篇的 FLOW。這篇沒寫 responsibility 欄,但範圍對得上。
- 筆記內容閘:合理。`_ns_git`、`_ns_batch_diffs`、`_notelines_prefetch` 屬「兩層共用的新寫筆記行抽取」,事後掃描也在這篇。
- loop-convergence-recording:r1 的 a3 已補進 lands_in。它的 KEY 寫著「讀它的只有 規格閘的推送前檢查、_door_for_loop(逃逸帳分門)與 doctor S14」(file: `docs/lumos-toolchain-knowledge/Systems/loop-convergence-recording.md:39`)。`_door_map` 會讓這行變舊,所以該篇要同步改。
- 一個漏的地方見 a1。

a1
severity: minor
blocking: 否:不改也不會做錯行為,只是現況說明少寫一篇,`def_names` 的說明可能落到不管它的節點。
引句:「集合由建索引的那支函式自己擁有——跟它既有的測試原文快取放在一起、照平台各記一份,再掛成「取測試原文」函式上的一個查詢入口」
- 範圍 3 改的是 `_platform_test_index`。這支函式現況記在 `test-profile-multiplatform`(file: `docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:56` 寫「`_platform_test_index(repo_root)`:惰性建『平台 → (method set, code haystack)』索引」)。
- 這篇不在 lands_in 的四篇裡。「索引多掛一個 `def_names` 入口」這筆現況,照字面只會寫進規格閘,而規格閘的 responsibility 沒有索引建構。
- 做法:lands_in 加 `Systems/test-profile-multiplatform`,或在規格閘那條寫明「索引多掛 `def_names`」並加 SEE 指向它。
- ⚠ 交編排者:`scripts/lumos` 是所有節點共用的檔,「該寫哪一篇」沒有機械判準。我判 minor,你可以放行。

不對齊共 1 條,其中 major 0 條。最嚴重的是 a1(落點漏列 `test-profile-multiplatform`,minor)。blocking 共 0 條。
