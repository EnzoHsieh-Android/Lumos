severity: minor

我只做了靜態比對:讀 r3-pack-code.patch 全文,加上對照 `/Users/enzo/harness/lumos-finish-order` 修後版(HEAD f3465047)的鄰居寫法。沒有跑測試,沒有重現修前和修後的行為,也沒有讀 r2-repro.txt 或 r2-fix.json 列的案例。修補的「修復效果」這一項我留未判定:靜態比對只能看結構,不能證明問題解決。

## 三問

### 1. 分層與依賴方向:對齊
- 掛鉤沒有自己算範圍,`pp_block_range_for` 仍只是問 `lumos push-range`,起點的單一來源還是 `_push_range_start`(`scripts/lumos:73199` 一帶)。
- 本機路徑也沒有另算一份:`_codeloop_default_range`(`scripts/lumos:86708`)用同一支 `_push_range_start`,只多傳 `extra_mainlines`。
- 空樹處理跟鄰居同一種寫法,都是在 `_EMPTY_TREE_SHA` 時換成 `_drift_empty_tree`(對照 `scripts/lumos:73478-73479`)。
- `_lens_default_base` 原本內聯的本機 main/master 迴圈,改成共用 `_local_mainline_extras`,這是收斂,不是新增。
- 掛鉤用 `grep -q 'dest="cl_push_old"' "$GRAPHCTL"` 探測舊版 lumos 認不認得新旗標,跟既有的 `_CL_KG`、`_PF_PR`、`_SG_PR` 探測同一套(`scripts/hooks/pre-push:511-525`)。
- `_codeloop_bookkeeping_code` 留成薄包裝,實作搬到 `_codeloop_bookkeeping_code_files`。新舊簽名都保留,舊呼叫端不用改。
- `_codeloop_default_range` 改回傳三元組,我 grep 過,呼叫端只有 `scripts/lumos:79843` 和 `:86893`,兩處都已改。

### 2. 命名與錯誤處理:大致對齊,有兩處 minor
- 訊息串流:阻擋類印 stderr,`lint-waive` 的順序提示印 stdout,跟那一支原本的 print 一致。
- 跳脫:點名檔名用 `_kill_esc`,分支名用 `_esc_clean`,都是既有工具。
- 錯誤回傳:新的 `擋下:…` 回 2,風格跟鄰居相同。
- 新增的函式命名都跟著 `_codeloop_*`、`_kt_*`、`_note_reread_*` 的前綴走。

### 3. 第二種做法:沒有 major
- 治理帳沒有新的讀法,盲判 fallback 還是走 `_codeloop_ledger_events` 加 `_kt_bj_fold`。
- 範圍推導沒有新的一套。
- 測試檔的判法重用 `_walk_test_files` 和 `load_test_profile`,跟 `scripts/lumos:77471` 一帶同一組函式。
- 兩條路徑「怎麼拿 `carried_from`」不同,見 F2。我判不準那是不是第二種做法。

## 不對齊條目

### F1 掛鉤內兩處各自判「遠端舊值本機找不到」
severity: minor
blocking: 否
引句:「_po=(); [[ "$_CL_PO" -eq 1 && ! "$_rsha" =~ ^0+$ ]] && git cat-file -e "$_rsha" 2>/dev/null && _po=(--push-old "$_rsha")」
佐證 file: `scripts/hooks/pre-push:658`
`pp_block_range_for` 已經有同一個判斷(全零或 `git cat-file -e` 找不到就退回),見 `scripts/hooks/pre-push:60` 附近。這裡又內聯寫了一份,而且正則寫法不同:`^0+$` 對上 `^0{40}(0{24})?$`。結構是對的,兩處判的條件實際相同,只是寫法分歧。
歸因:未判定。我沒有跑兩版比對,也沒有構造 force-push 後舊值不在本機的案例去看兩處是否真的會分歧。

### F2 兩條路徑各自拿情境題的 `carried_from`
severity: minor
blocking: 否
引句:「_cf = (((_rec or {}).get("dispositions") or {}).get(_KT_SIT_QID) or {}).get("carried_from")」
佐證 file: `scripts/lumos:79883`(盲判樣板路徑),對照 `scripts/lumos:79181`(`_kt_sit_verdict_one` 直接讀 `ent.get("carried_from")`)
兩處語意相同,取得方式不同,一處自己再讀一次治理帳表態,一處用判定函式已有的 `ent`。樣板路徑確實沒有現成的 `ent` 可用,所以我只標 minor。
歸因:未判定。

⚠ 交編排者:`scripts/lumos:24304` 的 `_fix_changed_tests` 用 `except Exception` 吞掉所有錯誤,當成「沒有測試檔改動」。我沒找到專案裡有同樣用法的鄰居可對,就沒有判它是否違反既有做法。

## 固定席合約行
派工詞列的 8 篇固定席節點,我沒有逐條去讀。這輪也沒有附其他圖譜節點,所以「這份 diff 會不會破壞合約」這一問**未判定**。

## 已驗與未驗
- 已驗(靜態):上面三問的對照,以及 `_codeloop_default_range` 呼叫端的簽名一致。
- 未驗:所有行為面(修復效果、修前修後比對、相鄰呼叫路徑)、帶 `-k` 的測試、固定席合約行。

不對齊共 2 條,其中 major 0 條
