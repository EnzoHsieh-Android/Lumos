severity: major

我只比對架構做法,沒跑測試。臨時目錄一開始就沒建,所以 `rm -rf /tmp/lumos-seat-work/體檢變慢/架構對齊-sonnet` 已照抄跑完,沒有東西被刪。

**1. 分層與依賴方向:大致對齊,已讀,無 finding。**
- 新函式都放在鄰居旁邊。
  - file: `scripts/lumos:16566` `_hay_has_def` 在 `clause_bindings` 正上方。
  - file: `scripts/lumos:22980` `_door_map` 與 `_door_for_loop` 同位置。
  - file: `scripts/lumos:55614` `_ns_batch_diffs` 與 `scripts/lumos:55646` `_notelines_prefetch` 緊接 `_ns_diff`。
- 依賴方向沒有反向或跨層。
  - 批次問 git 走既有的 `_ns_git`,再到 `_lens_git`。
  - file: `scripts/lumos:76405` `_lens_git` 的 `data=` 參數本來就在,註解寫明「不另寫第三個 git 包裝」。這次只是 `_ns_git` 多轉一個 `data`(file: `scripts/lumos:55587`),沒有新增 git 包裝。
- 旗標組成常數 `_NS_DIFF_ARGS`、`_NS_RENAME_ARGS`,與既有 `_DIFF_PIN_HUNK_ARGS` 同寫法。
  - file: `scripts/lumos:55599` `_DIFF_PIN_HUNK_ARGS`。
  - 這也呼應筆記內容閘裡「另寫一支 diff 呼叫而沒沿用旗標組」那條 PITFALL。

**2. 命名與錯誤處理:大致對齊,有 1 條 minor。**
- 失敗時回空值讓呼叫端退回,與既有寫法一致。
  - `_ns_batch_diffs` 回 None,`_notelines_prefetch` 查不到就逐個問。
  - file: `scripts/lumos:54574` `_nodehome_cat_blobs` 也是 git 失敗回 None、多筆時整批判不了。
- 命名(`_ns_`、`_notelines_`、`_door_`)與同族一致。
- 共用結果怎麼傳這一點不一致,見 a1。

a1
severity: minor
blocking: 否:不改也不會做錯行為,只是同一輪改動裡「共用結果」有兩種傳法。
引句:「體檢那段給它一個只建一次的。別的呼叫端(spec-trace、接手視圖、處置閘)一次只判一篇,照舊自己建。」
- file: `scripts/lumos:16683` `_clause_bindings_for(..., index=None)` 的 `index` 收的是「回索引的函式」,要呼叫才拿到值。
- file: `scripts/lumos:17335` `_spec_gate_latest_records(env, index=None)` 的 `index` 收的是已讀好的表。
- file: `scripts/lumos:22998` 同一輪新改的 `_door_for_loop(env, loop_id, doors=None)` 收的是已讀好的表。
- `index=` 這個名字在鄰居是「值」,這裡是「取值函式」。同一份 diff 裡,範圍 4 傳值、範圍 1 傳取值函式。

**3. 第二種做法:有 1 條 major。**

a2
severity: major
blocking: 是:不改,「平台測試索引的快取」會有兩套寫法,後人改索引時容易漏改其中一邊。
引句:「同一支函式換了一份原文就重掃(測試會這樣用)。」
- 既有做法:快取由索引建構函式自己擁有,放在閉包的 dict 裡。file: `scripts/lumos:26698` `mcache, hcache = {}, {}`(`methods_for`、`hay_for`、`loose_for` 各一份,見 `scripts/lumos:26709` 的 `lcache`)。
- 新做法:`_hay_has_def` 在消費端(`clause_bindings` 的呼叫端)用 `getattr(hay_for, "_lumos_def_names")` 和 `hay_for._lumos_def_names = cache`,把「有定義的名字集合」掛在索引函式身上。
  - 它用 `hit[0] is not hay` 判原文換了沒,還有 `except AttributeError` 的不快取退路。這是另一套快取、另一套失效判斷。file: `scripts/lumos:16572` 到 `scripts/lumos:16580`。
- 鄰居已有「掛在函式上」的先例,但擁有者是建構函式。file: `scripts/lumos:26727` `methods_for.profile_of = ...` 由 `_platform_test_index` 自己掛,註解寫明理由是「不用每個呼叫端各傳一次」。新做法是消費端懶掛,和這個先例不同。
- 為什麼不直接加第七個回傳值:筆記 `規格閘` 記過「給共用索引加回傳值,漏改消費點的錯連冒三次」。所以「別加回傳值」站得住,但站不住的是「改在消費端掛屬性」。
- 與既有做法對齊的辦法是在建構函式內建好,像 `profile_of` 那樣掛成 `hay_for.def_names`(或 `loose_for` 那樣的閉包快取),消費端只讀。
- ⚠ 交編排者:先例有兩面(掛函式有先例、擁有者不同),我判 major,你可降為 minor。

其餘三處不算第二種做法。
- 體檢裡 `_s5_box`、`_doors_box`、`_n_tree` 這種「空 list 當盒子、用到才建」的寫法是新樣子。但 file: `scripts/lumos:29040` `warn_box` 已有先例,而且範圍都在 `run_doctor` 單次呼叫內,對應計劃寫的「單次呼叫內快取」。
- `_door_map` 另寫了一條讀審查帳的路(自己 `_ledger_lines` 加 `json.loads`),沒走 file: `scripts/lumos:17696` `_spec_gate_ledger_index`。
  - 這條路本來就是舊 `_door_for_loop` 的寫法,這次只是搬出來。
  - 語意也不同:它只認有 `plan_risk` 或 `door` 的留痕,而 `_spec_gate_latest_records` 取最後一筆 spec-gate 留痕,所以不能直接替換。
  - ⚠ 舊債,不算這次引入,交編排者決定要不要追。
- 批次問 git 沒有新增 git 包裝,見第 1 問。

**4. 落點:有 1 條 minor。**
- 規格閘:合理。
  - `clause_bindings`、`_clause_bindings_for`、`_hay_has_def` 屬於 spec-trace 條款綁定,doctor 的條款綁定那段也在它管轄下。
  - 範圍 4 的 `_door_map` 另見 a3。
- check-n-recomputable:合理。`doctor` 的 Check N 區塊(`lumos:count` 重算,範圍 2)是它的家。這篇沒有 responsibility 欄,但範圍能對上。
- 筆記內容閘:合理。
  - `_ns_git`、`_ns_batch_diffs`、`_notelines_prefetch` 是它的零件。
  - 它的 responsibility 寫了「兩層共用的新寫筆記行抽取」,事後掃描也在這篇。這篇已寫了對應的 WHY(`筆記內容閘.md:56`)。
- 不必另開一篇。

a3
severity: minor
blocking: 否:只是現況說明少寫一篇,行為不會做錯。
引句:「單筆查詢的那支照舊可用(自動記逃逸在用),多一個選填參數收這張表。」
- 範圍 4 改的是 `_door_for_loop` 與新的 `_door_map`。這兩支現況說明目前寫在 `loop-convergence-recording`,不在 lands_in 的三篇裡。
  - 寫在 file: `docs/lumos-toolchain-knowledge/Systems/loop-convergence-recording.md:39`:「讀它的只有 規格閘的推送前檢查、_door_for_loop(逃逸帳分門)與 doctor S14」。
  - `規格閘` 的 responsibility 又寫「不負責逃逸帳的寫入語意」。
- 照字面只更新三篇,`loop-convergence-recording` 那行會變舊:新增了讀帳的 `_door_map`,也沒提「體檢整段讀一次」。
- 做法:lands_in 加 `Systems/loop-convergence-recording`,或把範圍 4 的說明併進 `規格閘`(它管風險低放行與審查帳留痕),二選一並同步修那行 KEY。

不對齊共 3 條,其中 major 1 條。blocking 共 1 條(a2)。最嚴重的是 a2:`_hay_has_def` 在消費端把快取掛在 `hay_for` 上,與平台索引快取由建構函式擁有的做法不同。
