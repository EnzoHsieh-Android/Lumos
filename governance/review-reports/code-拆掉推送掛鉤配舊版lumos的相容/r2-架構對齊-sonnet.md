severity: minor

## 範圍與歸因說明
- 這份第二輪修補的產品碼只有四處:`pre-push` 的知識庫判法、`pre-push` 探針的註解、`scripts/lumos` 的 `_HOOK_API_VERSION` 註解與 `cmd_push_summary` 的空結果分支(連同 `HELP_WHEN` 一句)。
- 握手本身(`hook-api`、`_PP_HOOK_API_MIN`)是第一輪的東西,不在這份修補差異裡。我只把它當對照,看新註解跟既有做法對不對得上。
- 我沒有在修前版本與修後版本各跑一次。第二輪案例表也說修前紅的原始輸出沒另存。下面的歸因只靠讀碼,沒有跑過兩版的證據,所以寫「未判定」。

## 問 1 分層與依賴方向:對齊,只有一條 minor
**對齊的部分**
- 新增的空結果分支放在 `cmd_push_summary` 內部,輸出到 stderr,回傳 0。這跟同函式既有的 `n == 0` 分支一致:掛鉤只看自己記的筆數決定擋不擋,lumos 只負責印。
  - 對照:`scripts/lumos` 的 `cmd_push_summary`(`print(_push_summary_quiet_line(status), file=sys.stderr)` 那段)。
  - 對照:`scripts/hooks/pre-push:942-947` 的註解與呼叫。
- 掛鉤沒有去組 lumos 才該知道的句子,lumos 也沒有去讀掛鉤原始碼。`_HOOK_API_VERSION` 新增的註解只是文字,沒有新的依賴。

**不對齊**:見下面 F1。

## 問 2 命名與錯誤處理:對齊
- 新的 stderr 句子沒有「擋下:」前綴,回 0。同函式裡跟它同類的靜默分支(`_push_summary_quiet_line`)也是這樣寫,沒擋就不用擋下前綴。
- 沒有新增函式或變數名。`have_vault` 沿用原名,沿用 `have_vault=1` 的整數旗標寫法。
  - 對照:`scripts/hooks/pre-push:487-493`,以及後面 `:648`、`:679` 的 `[[ $have_vault -eq 1 ]]` 用法。
- 掛鉤的 `-d` 判斷跟 `_vault_in` 的 `is_dir()` 語意相同。`_vault_in`(`scripts/lumos:46193-46209`)的條件是 `MOC` 且(`Verification` 或 `Systems`),掛鉤那行 `-d MOC && ( -d Verification || -d Systems )` 逐項相同。

## 問 3 第二種做法:沒有 major,只有一條重複寫法的 minor
- 「掛鉤介面版本」不是第二套相容機制,對照 `scripts/lumos` 既有的版本常數,結構相同:
  - `_DOOR_RULE_VERSION`(`:15333`)
  - `_NOTE_AUDIT_PROMPT_VERSION`(`:70966`)
  - `_TG_RB_VERSION`(`:70219`)

  這幾個都是整數常數加測試釘住。`_HOOK_API_VERSION` 也是整數常數,由 `t_prepush_hook_api_mismatch_blocks` 與 `t_prepush_hook_api_flags_pinned` 把關。
- `LUMOS_VERSION`(`:277`)是 release 手動 bump 的標籤,不比大小。新增的註解把兩者分清楚了。專案裡沒有 contract 版本或 install 版本之類另一套相容比對機制可以對照,所以不構成兩套。
- 「LUMOS-HOOK-API: <整數>」這種單行標記的握手方式,在專案裡已有先例:`LUMOS-BLOCKS:`(`pre-push:703-710`、`:738`)。
- 新增的暫存檔格式:無。
- 探針註解說三段探針(`--shard`、`--suite`、`--graph`)刻意不併進握手,理由是它們探的是工作樹裡的 `test_lumos.py`,不是 lumos。這是在解釋既有寫法,不是新做法。

### F1 知識庫判法在掛鉤裡又多一份,而且 `_vault_in` 的「候選規則只在這裡一份」那句已經不成立
引句:「if [[ $have_vault -eq 0 && -d MOC && ( -d Verification || -d Systems ) ]]; then」
對照:`scripts/lumos: `scripts/lumos:46193-46209``(`_vault_in`,docstring 寫「候選規則只在這裡一份(代碼審 r1 架構對齊席)」)
對照:`scripts/lumos: `scripts/lumos:11204-11213``(`find_vaults`,註解寫「跟 _vault_in 同一組候選規則」)
- 結構:專案已有「在別處複寫候選規則並註明同一套」的先例(`find_vaults`),所以這次是照既有做法再複一份。diff 的註解也寫明了為什麼不叫 python,並用 `t_prepush_standalone_vault_runs_gates` 實跑掛鉤來抓分岔。所以結構上不算第二種做法。
- 不一致:`_vault_in` 的 docstring 還宣稱規則只有一份,現在至少有 python 兩份加 bash 一份。守衛測試的四個案例(根目錄加 `Systems/`、加 `Verification/`、只有 `MOC/`、全無)只釘「根目錄型」。它沒有一個案例釘 `docs/knowledge` 與 `docs/*-knowledge` 這兩條判法。docstring 沒更新、守衛也沒有涵蓋全部候選,這是跟鄰居不對齊的地方。
- 歸因:未判定。這是靜態讀碼的結論,沒有跑修前修後的分岔實驗。不是行為回歸,只是這次修補新增的重複。

severity: minor
blocking: 否

## ⚠ 交編排者(鄰居本身不一致,不硬判)
- `scripts/hooks/pre-commit:41-46` 找圖譜目錄只認 `docs/*-knowledge`,不認 `docs/knowledge`,也不認根目錄型。`pre-push` 現在認三種,`pre-commit` 只認一種。
- 這在第二輪修補之前就存在,不是這次造成的。專案沒有統一的做法可對,所以我不判是否算漏。

不對齊共 1 條,其中 major 0 條

總結:最高嚴重度 minor
