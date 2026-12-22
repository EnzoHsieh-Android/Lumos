severity: minor

**1. 分層與依賴方向：對齊。**
- 新碼放在 `_init_config_skeleton` 同一區，緊接 Android 那組常數，位置跟鄰居一樣。
- 呼叫方向也一樣：`_init_config_skeleton` 呼叫 `_init_swift_note`，再呼叫 `_init_swift_pkg`。沒有跨層直呼。
- 對照：`_init_cs_note` 由 ``scripts/lumos: `44690` `` 的 `_init_config_skeleton` 呼叫，接法同在 ``scripts/lumos: `44810` `` 一帶。
- 「跑過的證據」那邊，`_RAN_EVIDENCE` 的列照舊用 `spec["re"]`，由 `_ran_evidence_re` 與 `_ran_evidence_check` 讀取（``scripts/lumos: `91142` ``）。
- 新增的 `_RAN_EVIDENCE_SWIFT_RE` 字串常數，跟 `_RAN_EVIDENCE_JS_RE`（``scripts/lumos: `90878` ``，jest 那列在 `91036` 取用）是同一種做法，不是新結構。

**2. 命名與錯誤處理：大致對齊，有一處探測接法不同。**
- 常數命名 `_SWIFT_PKG_SKELETON_RUN_CMD` 與 `_SWIFT_PKG_SKELETON_NOTE`，對齊 `_ANDROID_SKELETON_*` 和 `_CS_SKELETON_AMBIG_*`。
- 探測函式名 `_init_swift_pkg` 與 `_init_swift_note`，對齊 `_init_cs_ambiguous` 與 `_init_cs_note`。
- `_init_swift_pkg` 用 `os.scandir` 加 `except OSError` 回 False，跟 `_init_cs_ambiguous`（``scripts/lumos: `44668` ``）一樣，也沒有日誌。
- 不一致處見 A1。

**3. 第二種做法：沒有 major。**
- 沒有新開第二張「跑過的證據」表，只是換掉 Swift 那列的 `re`。
- `CODE_SKIP_DIRS` 是在原清單上加兩個名字，沒有另開清單。
- `_STACK_SCAN_SKIP`（``scripts/lumos: `44449` ``）本來就含 `.build` 與 `DerivedData`。兩張表原本就各有各的讀者，這次是補齊 `CODE_SKIP_DIRS`，不是新增第二套。
- 我在 scripts/lumos 裡找過，沒有既有的「Package.swift 純套件」探測可以重用。`Package.swift` 只出現在 ``scripts/lumos: `54664` `` 的依賴宣告檔名單，用途不同。
- `_init_swift_note` 自己重算 `profs`，跟 `_init_choice_preview` 與 `_init_cs_note` 的寫法同形，沒有另寫一套判定。

### A1 純套件探測沒走專案既有的「探測閉包」接法
severity: minor
blocking: 否
依據: file: `scripts/lumos:44676`（`_init_cs_probe`）、file: `scripts/lumos:44764`（`cs_ambig = _init_cs_probe(root)`）
引句:「note += _init_swift_note(body, root)   # Swift 純套件:說明多一句不開模擬器的替代指令(預設指令不換)」

- 鄰居 C# 與 Android 的做法：先在 `_init_config_skeleton` 開頭建一個「第一次叫才掃、之後沿用結果」的閉包（`_init_cs_probe`、`_init_android_probe`），再傳給 `_init_cs_note(body, cs_ambig)` 這類函式。
- 這次的 Swift 則是直接把 `root` 傳給 `_init_swift_note(body, root)`，函式內再呼叫 `_init_swift_pkg(root)`，沒有閉包。
- 實際行為其實是延遲的：`and` 短路，只有骨架含 `swift-xctest` 時才會掃根目錄。所以只是接法形狀不同，不會多掃。
- 結構本身是對的，因此列 minor。

不對齊共 1 條，其中 major 0 條
