severity: clean

**問 1 分層與依賴方向:對齊**
- 新碼放的位置和鄰居一樣。`_init_swift_pkg`、`_init_swift_probe`、`_init_swift_note` 緊接在 Android 常數後面、C# 那組前面(`scripts/lumos` 約 44615–44660 行),跟 `_ANDROID_SKELETON_*`、`_CS_SKELETON_*` 同區。
- 呼叫方向和 C# 一致:`_init_config_skeleton` 先建 `swift_pkg = _init_swift_probe(root)`,再把函式傳給 `_init_swift_note(body, swift_pkg)`。這跟 `cs_ambig = _init_cs_probe(root)` 傳給 `_init_cs_note(body, cs_ambig)` 一樣。對照:`` file: `scripts/lumos:44690-44710` ``(`_init_cs_probe`、`_init_cs_note`)和 `` file: `scripts/lumos:44744` ``(`_init_android_probe`)。
- 沒有跨層直呼。證據樣式只動表裡 Swift 那一列的 `re` 值。讀者 `_ran_evidence_check`(`` file: `scripts/lumos:91160` ``)、`_ran_evidence_re`(`:91154`)和 `_kill_cap` 的 `keep_re`(`:34330`)都沒改,仍照 `spec["re"]` 取值。
- 修補差異把 `_init_swift_note(body, root)` 改成接 probe 函式,是補上第一輪「接法跟鄰居不同」的缺口。這一步讓依賴方向跟 C# 完全一致。
- `CODE_SKIP_DIRS` 只是在既有集合裡加兩個名字,沒有新增讀者或呼叫路徑。

**問 2 命名與錯誤處理:對齊**
- 常數和函式名套用現有前綴:`_SWIFT_PKG_SKELETON_RUN_CMD` / `_NOTE` 對應 `_CS_SKELETON_*`、`_ANDROID_SKELETON_*`,`_RAN_EVIDENCE_SWIFT_RE` 對應 `_RAN_EVIDENCE_JS_RE`(`` file: `scripts/lumos:90890` ``)。
- 錯誤處理和 `_init_cs_ambiguous`(`` file: `scripts/lumos:44673` ``)相同:`os.scandir` 包 `try/except OSError`,列不出就回「不是」,不印日誌、不丟例外。
- `_RAN_EVIDENCE` 表的 Swift 那列欄位齊全,仍是 `re` / `measured` / `fix_hint` 三個具名欄位,跟 jest 那列(`` file: `scripts/lumos:91040-91060` ``)一樣。`re` 改用獨立常數、`measured` 與 `fix_hint` 附實測日期,寫法同 jest 與 vitest。
- 測試名 `t_swift_ran_evidence_two_frameworks` 和 `t_swift_init_run_cmd_package_vs_xcode` 用 `t_swift_` 開頭,跟既有的 `t_swift_profile_discovery`(`` file: `scripts/test_lumos.py:4098` ``)同一個前綴。鄰居另有 `t_ran_evidence_*`、`t_init_*` 的命名,兩種寫法在專案裡都有先例,所以不判不一致。
- 測試的實作對照:這份 diff 的測試沿用 `_rrf_init`(`t_init_csharp_ambiguous_solution` 在用)和 `_fs_discover`(`` file: `scripts/test_lumos.py:118338` ``)。
- 筆記的摘要行前綴(`PITFALL:` / `RULE:` / `WHY:`)和方括號鍵,跟 `CLAUDE.md`〈寫筆記時〉那張表一致。

**問 3 第二種做法:沒有**
- `CODE_SKIP_DIRS` 與 `_STACK_SCAN_SKIP`(`` file: `scripts/lumos:44449` ``)本來就是兩張表。後者早就有 `.build` 與 `DerivedData`。這次把前者補上,是追平既有的另一張表,沒有新開第三張。
- 證據樣式沒有另開第二張表,仍在 `_RAN_EVIDENCE` 的 Swift 那列。
- 對照 `_init_choice_preview`(`` file: `scripts/lumos:44660` ``),`_init_swift_note` 內有一份同樣的兩行「平台 profile 集合」算式(`` file: `scripts/lumos:44727` ``)。我判斷不算第二種做法,因為專案裡沒有現成的共用函式可呼叫。C# 與 Android 那種「在 `json.dumps(body)` 裡找 run_cmd 字串」的偵測法,在這裡行不通:Swift 的預設指令沒換,run_cmd 字面跟純 Swift 專案、Xcode 專案都一樣。這點列為 ⚠ 交編排者知悉,不計入不對齊。

**修補差異那 173 行有沒有帶進新的不一致:沒有**
- 實質改動只有兩處。一是新增 `_init_swift_probe`,二是 `_init_swift_note` 的參數由 `root` 改成 `swift_pkg` 函式,呼叫點跟著改。這兩處都往 C# 與 Android 的做法靠。
- 其餘是 canary 與 governance 的日誌檔、`Systems/lumos-cli-lifecycle.md` 的筆記。筆記新增的 `WHY:` 行附了 `[出處:]`、`[因:]`、`[不選:]`、`[test:]`,格式照規範。

不對齊共 0 條,其中 major 0 條
