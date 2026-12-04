severity: major

審查範圍:只審凍結快照 r1-snapshot.md。對照 repo 為 `/Users/enzo/harness/lumos-finish-order`,沒有跑測試,只讀程式與圖譜。

## 問 1 分層與依賴方向:部分不對齊

掛鉤端對齊。`pp_block_range_for` 本來就是「問 `lumos push-range`、失敗退回 `pp_range_for`、被訊號中斷就停」。設計只拿掉「遠端舊值全零才問」的條件,沒有在 bash 另寫一份起點算法。
file: `scripts/hooks/pre-push:67-80`

本機 check 端有分歧。設計只把 `_codeloop_guard_verdict` 不帶 `diff_range` 那段改走 `_push_range_start`。同一支 check 的鄰居仍各算各的起點:
- 盲判的 `_kt_bj_segments` 沒給範圍時,走 `_codeloop_default_range`,進而走 `_lens_default_base`。
  file: `scripts/lumos:79543`、`scripts/lumos:86355-86360`
- 表態範圍 `_codeloop_disp_range` 走 `_mainline_ref` 的固定順序第一個。
  file: `scripts/lumos:79296-79308`
- `_codeloop_disp_range` 的說明寫明「兩邊範圍一對不上盲判就核不到」。這正是設計改完後會發生的情形。
  file: `scripts/lumos:79296-79300`

見 F1、F2。

## 問 2 命名與錯誤處理:大致對齊

- `_finish_order_hint` 的命名與 `_cap_hint`、`_kill_path_hint`、`_anchor_migration_hint` 同形。
  file: `scripts/lumos:19999`、`scripts/lumos:27977`、`scripts/lumos:7090`
- `test-gap` 與現有類別 `name-collision`、`output-path` 同為連字號。
  file: `scripts/lumos:24099`
- 範圍 1 的 `_PUSH_START_UNKNOWN` 走 fail-open 記帳,與現行 `_gate_failopen(...算不出 merge-base)` 同一種寫法。
  file: `scripts/lumos:86522-86527`
- `reread-record` 找不到預設報告時 rc2,與 `cmd_push_summary` 的 rc2 寫法一致。
  file: `scripts/lumos:73286` 之後的 `cmd_push_summary`
- 唯一不一致見 F3。

## 問 3 第二種做法:有

- 範圍起點:本機 check 改走 `_push_range_start`,盲判與表態仍走舊算法,見 F1。
- 另加主線候選的做法:見 F2。
- 盲判票的沿用:見 F4。
- 收尾順序單源與手冊比對的守衛有先例,不算新做法。`t_prepush_cl_reason_table_matches_lumos` 就是「程式單源、另一份照抄、測試比對」。
  file: `scripts/test_lumos.py:87784`
- `carried_from` 與表態條目上既有的 `carried: True` 不衝突:一個在條目層,一個在紀錄層。
  file: `scripts/lumos:86332`

## 問 4 落點:漏一篇

七篇 lands_in 涵蓋了:
- 三篇掛鉤的家:`棧別提問表態閘`、`bound-tests-gate`、`存量漂移守衛`。三篇的 about_code 都列了 `scripts/hooks/pre-push`。
- `scripts/lumos` 的相關家:`pitfalls-code-loop`、`代碼審修正關卡`、`筆記內容審`(reread-prepare 與 reread-record 的家)。

漏的是兩份手冊 `skills/lumos-code-loop/SKILL.md` 與 `commands/06-代碼審與推送.md`。它們的家是 `Systems/每輪修補差異派工`(about_code 列了這兩份加 `reference.md`),不在 lands_in 裡。見 F5。

另外 `派工鏡頭` 的 about_code 只有 `scripts/lumos`。範圍 9 的跨 repo 派工是改手冊,實際落在 `每輪修補差異派工`。

## Findings

### F1 範圍起點仍有三套,盲判與表態沒跟著改
引句:「分離 HEAD 照舊走 `_codeloop_default_range`」
severity: major
blocking: 是——引入第二種做法:check 改走 `_push_range_start`,同一支 check 的盲判(`_codeloop_default_range`)與表態範圍(`_codeloop_disp_range` 的 `_mainline_ref`)留在舊算法。
- file: `scripts/lumos:79543`、`scripts/lumos:79296-79308`
- 〈範圍〉1 與 WHY 都宣稱「起點只算一處」,與事實不符。
- 合過主線時,check 的範圍變成分岔點起算,盲判材料仍以舊起點切段。
- 段身分綁範圍切出的 hunk,兩邊對不上盲判就核不到(`scripts/lumos:79296-79300`)。
- `Systems/pitfalls-code-loop` 已有 REVISIT:2026-11-13,要把表態範圍改成共用 `_lens_default_base`,這份設計沒接。
- 建議:設計明寫盲判與表態範圍一起收進同一支,或寫明刻意不改的理由與回頭條件。

### F2 另加主線候選的做法在 `_push_range_start` 與 `_lens_default_base` 各有一份
引句:「`_push_range_start` 多一個選填參數收」
severity: minor
blocking: 否——候選清單與挑法都重用 `_push_mainlines` 與 `_push_pick_base`,結構對;但「本機 main/master 另加」會在兩個函式各有一份。
- file: `scripts/lumos:73329-73362`(`_lens_default_base` 的 `include_local` 已做這件事)
- file: `scripts/lumos:72971`(`_push_range_start`)
- `pitfalls-code-loop` 的 WHY 寫過「不另立第三套主線判法」。
- 另外「取上游遠端、退回 `_lens_default_remote`」也重複了 `_lens_default_remote(tip=None)` 已做的上游遠端選法。
- ⚠ 要不要把 `_lens_default_base` 改成呼叫 `_push_range_start`,鄰居本身沒有定論,交編排者。

### F3 `_merge_side_start` 的回傳契約被改
引句:「`_merge_side_start` 遇到空樹或全零起點、而目標版本是兩個母的合併提交時」
severity: minor
blocking: 否——結構沒錯,但錯誤處理的位置不一致。
- file: `scripts/lumos:78340-78353`
- 現行「全零或空樹起點回 `(None, None)`」就是「不適用、不講理由」。
- 母的判斷本來在 `_merge_side_parents` 與 `_codeloop_merge_side`(docstring 明寫一般推送不多一句雜訊)。
- 設計把母判斷塞進 `_merge_side_start`,等於在兩個函式各判一次是不是合併提交。
- 較順的位置是 `_codeloop_merge_side`,它已經在拿母。

### F4 盲判票的來源有兩套:合併側帳與 `carried_from`
引句:「核盲判時目標分支沒有某段的盲判票,改讀 `carried_from` 那個分支同一段身分的票」
severity: minor
blocking: 否——是否算「第二種」判不準。
- 現有 `_codeloop_merge_side` 已有「認合進來那一側、改讀那一側的帳」的機制。
  file: `scripts/lumos:78380` 起;`_kt_bj_read` 的 `raw` 參數(`scripts/lumos:79076-79085`)
- 設計 7 自己說首推空樹時合併側不適用,所以另開 `carried_from`。兩者互補,但會有「兩條都能讓盲判跟著別的分支走」的路徑。
- ⚠ 專案裡沒有既有做法可直接對照,交編排者裁。

### F5 lands_in 漏手冊的家
引句:「skills/lumos-code-loop/SKILL.md 與 skills/lumos-project-notes/commands/06-代碼審與推送.md 各放一份同順序的」
severity: minor
blocking: 否——只是落點漏列,不是機制問題。
- 兩份手冊的家是 `Systems/每輪修補差異派工`,它不在 lands_in 的七篇裡。
- 〈做法〉14「lands_in 七篇各補一條」會讓手冊的〈收尾順序〉與 `_FINISH_ORDER` 守衛,以及跨 repo 派工第一條,沒有一個家可以寫。
- 建議補列 `Systems/每輪修補差異派工`。`派工鏡頭` 是否仍需列,看寫進哪篇。

不對齊共 5 條,其中 major 1 條
