severity: minor

## 1. 分層與依賴方向:對齊

- **規則包骨架**跟 C# 那一包一致:三級分目錄、三支 sgconfig、覆核目錄放 `.gitkeep`、樣本按規則分 good/bad,自檢沿用 Kotlin 目錄的共用 `check.py`。對照 file: `configs/ast-grep/csharp/sgconfig.yml:1`。
- **`utils` 加 `matches`** 是既有寫法。修補新增的 `sleep-call` 跟 `nullish`、`null-scope-args` 同一種用法。對照 file: `configs/ast-grep/csharp/rules-unwired/cs-metriccollector-null-scope.yml:1`。
- **健檢提醒**走既有的 `_lint_stack_unwired`,只多一個 `wired` 判法參數,沒有另寫一份掃描。範本路徑抽成 `_lint_toolchain_base`、`_lint_pack_cmd`,Kotlin 也改用它。對照 file: `scripts/lumos:44969`、`scripts/lumos:45086`。
- **樣本排除**照已裁定直接寫進 `_RULEPACK_SAMPLE_RE`,沒有跨層直呼。

## 2. 命名與錯誤處理:對齊

- `_SWIFT_PACK_*`、`_swift_pack_template`、`_swift_pack_advice`、`_swift_pack_unwired` 跟 SwiftLint、Kotlin 那幾支的命名法一致。對照 file: `scripts/lumos:44961`、`scripts/lumos:45025`。
- 壞宣告檔與工具鏈本體仍由共用函式統一略過。值不是清單時不當掉,也不重複講格式檢查已經會講的事。
- 型錄欄位、代號前綴、停放與接閘的用詞跟 C# 型錄一致。對照 file: `skills/csharp-idioms/checks-catalog.md:234`。
- 技能文件不貼宣告命令、改指健檢範本,跟 C# 的做法不同,但這是計劃定的,沒有列為發現。

## 3. 第二種做法:大致對齊,一條小的

修補把 Swift 測試原本自寫的掃描和自檢呼叫,收回到 `_cspack_lines`、`_cspack_cli`,這是往對齊走。剩下複本建立那一段還是自己寫的。

## F1 改壞用的規則包複本在 Swift 測試裡另寫一段

severity: minor
blocking: 否
依據: file: `scripts/test_lumos.py:158657`
引句:「_sh.copytree(repo / _SWPACK_REL, root / _SWPACK_REL)」

- **說明**:C# 有 `_cspack_copy()`,負責把規則包、型錄、技能文件照原相對位置複製到暫存目錄。這次修補替 `_cspack_cli`、`_cspack_lines` 加了參數給 Swift 用,`_cspack_copy` 沒跟著加。`t_swift_rulepack_samples` 因此自己做 `mkdtemp`、`copytree`、`mkdir`、`copy2`,在 `scripts/test_lumos.py:161182` 一帶。
- **建議**:`_cspack_copy` 也收同一個 `spec`,或收 `(pack, catalog, skill)`,Swift 改呼叫它。迴圈裡每輪把兩支文件還原的那幾行可以保留。
- ⚠ **嚴重度交編排者**:判準寫的是繞過既有共用函式另寫一份算 major。我判 minor,因為現有的 `_cspack_copy` 寫死 C# 路徑、不能直接拿來用,而且只是幾行測試搭架子的程式,不影響產品行為。

不對齊共 1 條,其中 major 0 條
