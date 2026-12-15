severity: minor

鎖檔 `…58dd2c36….json.warming` 與同名 `.json` 都不存在,所以我沒動任何鎖。我的臨時目錄已用字面指令刪除。

**問 1 分層與依賴方向:對齊。**
- 新碼(`_choice_layer_src_*`、`_choice_layer_home_secs`)全放在既有 `_choice_layer_*` 群組旁,依賴方向和鄰居一樣,沒有跨層直呼。
- 讀家節點開頭欄位時,這份 diff 重用了既有的 `_note_summary_entries`、`parse_decisions`、`INVARIANT_RE`、`CHECKPOINT_RE`、`IRREVERSIBLE_RE`、`_slot_strip_keys`,用法同 `scripts/lumos:56582`。
- 作廢判斷已改成 `_ns_superseded`(`scripts/lumos:59644`),上一輪另寫的 `_CHOICE_LAYER_SRC_GONE_RE` 已刪。這是修補消掉第二套做法。
- 家節點對照改走 `homes.get(_nodehome_key(rel), [])`,和 `scripts/lumos:17793`、`scripts/lumos:79222` 同寫法。
- 讀 git log 改走 `_secev_git`。這支包裝已有 secev 以外的呼叫端(`scripts/lumos:55241`),不算首例跨域。但選擇點判讀鄰居是直接用 `_lens_git_dl`(`scripts/lumos:91970`),兩邊本來就不一致,見下方 ⚠。

**問 2 命名與錯誤處理:對齊,有一處小不一致。**
- 命名照 `_choice_layer_<名>` 前綴,常數照 `_CHOICE_LAYER_SRC_*`,和 `_CHOICE_LAYER_QUOTE*` 一致。
- 錯誤回傳用 `(結果, None)` 或 `(None, 一句原因)`,和鄰居 `_choice_layer_basis_errs` 一致。
- git 失敗用 `_kill_esc(...)[:120]` 消毒後截短,和同層寫法一致。
- 引句比對仍走 `_kt_sit_quote_norm`(`scripts/lumos:86771`)與既有的 `_choice_layer_quote_in`,圍欄用既有的 `_choice_layer_fence`(`scripts/lumos:93839`)。
- 小不一致只有一處,在下面 finding 1。

**問 3 第二種做法:沒有。**
- 上一輪有兩處第二種做法,這份修補把兩處都改回既有做法:
  - 自創的作廢正則,改回 `_ns_superseded`。
  - 自創的 `:(literal)` 路徑包法,改回專案慣用的 `--literal-pathspecs`(`scripts/lumos:29469`、`scripts/lumos:53925`、`scripts/lumos:71588`)。`scripts/lumos:66714` 的註解明說 `:(literal)` 與 `--literal-pathspecs` 併用會出空輸出。
- 新的位元組截斷(`_choice_layer_src_cut`)是附材料額度專用,沒有現成的 UTF-8 位元組截斷函式可重用。`_gist_cut`(`scripts/lumos:24840`)是 80 字元的句截斷,語意不同,不算重複。

**Finding 1:`_choice_layer_src_homes` 的 docstring 與寫法不符(修補新引入)。**

引句:「改到那支檔的家節點(_impact_home_map 取圖譜內路徑,同 _choice_test_order 那一套;讀不到的跳過)」

- 修補前這支函式用 `_home_systems`,正是 `_choice_test_order`(`scripts/lumos:91804`)那一套。
- 修補後改成直接取 `homes.get(_nodehome_key(rel), [])`,不再走 `_home_systems`(`scripts/lumos:91799`)。
- docstring 還寫「同 _choice_test_order 那一套」,字面上對不上。
- 程式本身不算第二種做法,因為 `scripts/lumos:17793` 和 `scripts/lumos:79222` 也是這樣直取。
- 只是文字宣稱的對照物與實際不符,接手的人會誤以為家節點名有經過 `link_target` 正規化。
- 歸因:有證據的修復引入。
severity: minor
- blocking: 否

**⚠ 交編排者(鄰居本身不一致,我不硬判):**
- 取家節點:`_home_systems` 路線(`scripts/lumos:88297`、`scripts/lumos:93737`、`scripts/lumos:96473`)和直取 `homes.get(_nodehome_key(..))` 路線(`scripts/lumos:17793`、`scripts/lumos:79222`)並存。前者回的是去掉 `.md` 的節點名,後者回圖譜內路徑(note rel,帶 `.md`),這支函式需要後者,所以選直取站得住腳。
- 包 git:選擇點判讀鄰居用 `_lens_git_dl`(`scripts/lumos:91970`),修補改用 `_secev_git`(`scripts/lumos:10879`,多帶一個 `-c log.showSignature=false`)。`_secev_git` 這個名字帶 secev 前綴,但 `scripts/lumos:55241` 已有非 secev 的呼叫端。

不對齊共 1 條,其中 major 0 條
