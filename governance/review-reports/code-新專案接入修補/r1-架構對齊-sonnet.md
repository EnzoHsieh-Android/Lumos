severity: minor

先給結論：這份 diff 沒有引入第二種做法，也沒有跨層直呼。有一處輸出管道跟鄰居不一致，是 minor。

**1. 分層與依賴方向：對齊**
- 新函式都放在它們服務的指令旁邊，都是檔案最上層的 `_` 開頭函式，沒有新層：
  - `_project_unwired`、`_install_project_hint` 放在 `cmd_install` 旁。
  - `_print_vendored_copy` 放在 `_vendor_toolchain` 旁。
  - `_anchor_files_for` 放在 `ANCHOR_FILES` 旁。
  - `_enforcement_root` 放在 `enforcement_status` 旁。
- `_project_unwired` 呼叫 `_vault_in` 和 `scripts/lumos` 檔案存在檢查，是既有做法：`_vault_in` 在 `scripts/lumos:39426`，註解說候選規則只在那裡一份。
- 判斷「是不是工具鏈 repo」沿用 `_is_toolchain_repo`（`scripts/lumos:37502`），跟 `_stack_ext_counts` 的呼叫方式一致。
- `_anchor_files_for` 用 `_VENDORED_ALL`（`scripts/lumos:37416`）取交集，沒有另開清單。
- `_anchor_files_for` 只在 `cmd_anchor_approve`（`scripts/lumos:41901`）使用。`ANCHOR_FILES` 在這份 diff 之外只剩一處文字提示引用（`scripts/lumos:41869`），沒有別的讀取端被漏改。
- `_enforcement_root` 是把 `enforcement_status` 裡原本內嵌的 cwd 向上找 `.git` 抽成函式，行為不變。它跟 `_anchor_repo_root`（`scripts/lumos:39495`）是同一個慣例，兩邊都寫著「同慣例」。這是抽出，不是新增第二種做法。
- `_nodehome_is_skeleton` 在 `_nodehome_evaluate` 的 S15 段被呼叫，鄰居也在同段用 `note["type"]`、`note["status"]` 做同類過濾。

**2. 命名與錯誤處理：大致對齊，一處不一致**
- 命名都是 `_動詞或名詞_對象` 的小寫底線，跟 `_vendored_pending`、`_nodehome_*` 同一型。
- `_install_project_hint` 的 git 呼叫跟 `cmd_teardown`、`cmd_deinit` 同型：`git rev-parse --show-toplevel`，加 `errors="strict"`（`scripts/lumos:36657`、`scripts/lumos:36724`）。那兩處失敗會擋下，這裡是提示函式，失敗回 None，語意不同但合理。
- 自我 repo 判斷用 `Path(__file__).resolve().parent.parent`，跟同檔 `cmd_install` 的 `_src_repo`（`scripts/lumos:36520`）同寫法。
- 閘門過濾回 rc0 或 rc3 的方式、`_LINT_NEW_CLI_*` 常數命名，跟既有的 `_LINT_NEW_CLI_RC3` 同型。
- 不一致（見 finding 1）：新的 `⚠` 提示印到 stdout。

**3. 第二種做法：沒有，逐項核對如下**
- 「是不是工具鏈 repo」：用的是既有的 `_is_toolchain_repo`，沒有另寫判法。
- 工具檔清單：用 `_VENDORED_ALL`，沒有另開清單。
- 範本佔位行：
  - `_ns_tag_hints_collect` 的 `line[len("RULE:"):].strip()` 跟 `context_marker_warnings`（`scripts/lumos:5158`）的「冒號後空的骨架行不唸」是同一判法，註解也寫明。
  - `_nodehome_is_skeleton` 另寫了一個 `[A-Z][A-Z-]*:` 的正規式，而不是用既有的 `SYMBOL_RE`（`scripts/lumos:4298`）。這是同功能的第二份「空前綴」判法，但它多判了「正文只有標題」，是新增功能，不是重做 `context_marker_warnings`。前綴集合是否會漂移，是 ⚠，見下。
- 副檔名處理：
  - `_stack_ext_counts` 在迴圈裡內嵌 `fn.lower().endswith(".gradle.kts")`，跟 `_tg_kind`（`scripts/lumos:56455`）的內嵌 `name.endswith((".gradle", ".gradle.kts", ".kts"))` 是同一寫法。
  - 既有的 `_STACK_GUESS_SKIP_EXTS`（`scripts/lumos:38199`）是只按副檔名比對，擋不了 `.gradle.kts`（它的副檔名是 `.kts`，而一般 `.kts` 照算），所以沒有現成函式可以重用。

**Findings**

1. 新的 `⚠` 提示輸出管道跟鄰居不一致。
severity: minor
   blocking: 否
   引句:「print(f"⚠ {bindir} 不在當前 PATH —\n{hint}", file=sys.stderr)」
   對照佐證:新碼 `scripts/lumos:36532`（`print(_hint)` 印到 stdout，訊息以 `⚠ 這個專案還沒接上` 開頭）；既有鄰居 `scripts/lumos:36529`（PATH 的 `⚠` 一律 `file=sys.stderr`）、`scripts/lumos:36511`（`⚠ … 已存在` 也是 stderr）。
   說明：`cmd_install` 裡所有 `⚠` 都走 stderr，只有 `✓` 和資訊行走 stdout。新提示以 `⚠` 開頭卻走 stdout，有人 `2>/dev/null` 或只讀 stderr 抓警告時會漏掉。

**⚠ 交編排者（判不準，不硬判）**
- `_nodehome_is_skeleton` 的 `[A-Z][A-Z-]*:` 與既有 `SYMBOL_RE`（`scripts/lumos:4298`）是兩份「空前綴」判法，且 lint 路徑（`context_marker_warnings`）與提交時路徑（`_nodehome_is_skeleton`）判的是不同層級（逐行與整篇）。我沒找到專案已有「整篇是不是空殼」的判法可對，所以不判 major。想收斂的話可以把前綴比對改用 `SYMBOL_RE`，這是編排者的選擇。
- `_enforcement_root` 的 cwd 向上找 `.git`，現在在 `scripts/lumos:39495` 和 `scripts/lumos:41410` 各有一份（`scripts/lumos` 其他處可能還有）。這是既有重複，這份 diff 只是把內嵌那份抽成函式，沒有增加份數，所以不計入。
- 表態記錄那 5 題都答 na，跟這份 diff 的內容相符，沒有發現矛盾，不需要寫張力形狀。

不對齊共 1 條,其中 major 0 條;max severity: minor。
