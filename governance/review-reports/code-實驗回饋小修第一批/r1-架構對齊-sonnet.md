severity: minor

我沒有動鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/1b55d4b8e1cee3250c8da8f7242fe2cd6f0e4836315b91c6e49f103f2118501e.json.warming`,也沒有改 repo 的任何檔案。

## 1. 分層與依賴方向:對齊

- `_kill_merge_need` 放在 `scripts/lumos:29934`,緊接在 `_kill_merge_ready`(`scripts/lumos:29911` 一帶)之後。
- 它是不碰狀態的模組級小函式,跟 `_choice_merge_base_cap`(`scripts/lumos:29008`)、`_kill_merge_off`、`_kill_measure_singles` 同一種形狀。
- 呼叫端只有同一族的 `_kill_merge_ready`(`scripts/lumos:29928`)與 `_kill_measure_singles`(`scripts/lumos:30134`),沒有跨層直呼。
- `c.baselines` 本來就在 `cmd_guard_kill` 建的現場物件裡(`scripts/lumos:28632`),`_kill_measure_singles` 也一直在讀它。`_kill_merge_ready` 改讀它,沒有新增依賴。
- 測試的 `SimpleNamespace` 都補上 `baselines={}`,三處手法一致。

## 2. 命名與錯誤處理:有三處跟既有寫法不一致

- 新函式名 `_kill_merge_need` 跟 `_kill_merge_*` 同前綴。
- 傳回值 `(支數, 秒數)` 的順序,跟 `_kill_merge_off(need=...)` 原本的格式一樣。
- WHY 行的 `[出處:][因:][不選:][test:]` 寫法,跟 `Systems/guard-kill.md` 既有的 WHY 一致。
- 分份提示用 `{"missing": ..., "disagreements": ...}.get(mode, "")`,沿用同函式下方 `_cmd_codeloop_bj_template` 已有的 mode 對照寫法。

不一致的有三處。

**不一致 A:判斷耗時是不是數字,自己內聯寫了一份。**
- `_kill_merge_need` 內聯了 `isinstance(el, (int, float)) and not isinstance(el, bool)`。
- repo 已有 `_secev_num`(`scripts/lumos:8822`)做同一件事。
- 同批 baselines 的其他讀者(`scripts/lumos:30045` 的 `sum(c.baselines[...][2] ...)`)讀耗時欄時不加這種防護。
- 我不確定算不算違規:`_secev_num` 名字屬於資安證據那一塊,跨領域呼叫可能也不自然,所以標 ⚠。

引句:「known += el if isinstance(el, (int, float)) and not isinstance(el, bool) else unit」
severity: minor
blocking: 否

**不一致 B:新測試名沒有沿用兄弟測試的前綴。**
- 時限提示的鄰居叫 `t_choice_kill_merge_budget_hint`、`t_choice_kill_merge_budget_edge`(`scripts/test_lumos.py:147290` 起)。
- 新測試叫 `t_kill_merge_need_*`,輔助函式叫 `_kmn_ready`;鄰居用的輔助函式是 `_ckm_ready_ctx`。
- 副作用是 `-k choice_kill_merge` 這種子集跑不到它們。

引句:「def t_kill_merge_need_counts_uncached():」
severity: minor
blocking: 否

**不一致 C:盲判測試名的前綴跟既有的不同。**
- 既有盲判測試全是 `t_blind_judge_*`(`scripts/test_lumos.py:132705` 起),只有新測試用 `t_bj_`。
- 只有輔助函式 `_bj_setup`、`_bj_run` 用 `_bj_`,測試函式沒有先例。
- 新測試的名字還被寫進兩篇筆記的 `[test:]`,之後要改名得連筆記一起動。

引句:「def t_bj_steps_use_missing():」
severity: minor
blocking: 否

## 3. 第二種做法:沒有引入,有一處說明有誤

- **時限估算**:沒有第二套算法。
  - 時限門(`_kill_merge_ready`)與量基準收手(`_kill_measure_singles`)現在共用 `_kill_merge_need`,原本分兩處各寫一次,反而收斂成一份。
  - 倍數仍是原本的 `_CHOICE_MERGE_BUDGET_K`(`scripts/lumos:28916`)。
  - 收手判斷 `avg * left * K`(`scripts/lumos:30135`)用的是同一個倍數。
- **用 `src_tag` 關橫幅**:不是新的分流方式。
  - `banner = src_tag != _CHOICE_KILL_GATE` 跟 `scripts/lumos:28770` 不寫殺傷力帳本是同一個判斷,回傳碼不變,也是沿用既有分流。
  - 它另外存成 `banner` 變數,沒有回頭讓 `scripts/lumos:28770` 共用,但這只是寫法,不是第二種做法。
- **文字不精確**:`_kill_merge_need` 的說明寫「同一個算法,跟 `_choice_merge_base_cap` 用的已量耗時同源」。
  - 兩者只有「讀同一份基準耗時」這點同源。
  - `_choice_merge_base_cap` 是 `max(總和 × 2, 下限)` 再夾住剩餘時限,用來定逾時上限。
  - `_kill_merge_need` 是 `(缺的支數 × 單價 + 已量總和) × 1.5`,用來擋時限門。
  - 用途與倍數都不同。說明寫成同一個算法,會讓下一個人誤以為兩處要同步改。標 ⚠。

引句:「合併時限門用單價當 unit,量基準收手時用已量的實測平均(同一個算法,跟 _choice_merge_base_cap 用的已量耗時同源)」
severity: minor
blocking: 否

不對齊共 4 條,其中 major 0 條
