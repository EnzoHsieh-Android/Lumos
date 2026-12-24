severity: major

## 三問

### 1. 分層與依賴方向:對齊
- 測試入口向主程式借函式的方向沒變:`_suite_text()` 呼叫 `_load_lumos_inproc()._suite_bundle`,跟既有「執行器讀活的常數、不抄第二份」一致。
- 安裝路徑仍在 `_vendor_toolchain` 與 `_vendored_pending` 內,寫檔沿用 `_write_bytes_atomic`。
- 驗簽仍由 `cmd_anchor_verify` 分派,推送掛鉤與 CI 照舊只呼叫指令。
- `_sc_judge` 原本自己讀清單檔,改走 `_anchor_registered`,是收斂成一支。
- 沒有看到跨層直呼。

### 2. 命名與錯誤處理:大致對齊,一處不對齊(F2)
- `SuitePartsError(ValueError)` 跟既有的 `_TrxLimit`、`_SecaprTooLong` 同一種寫法(file: `scripts/lumos:45481`)。
- 「擋下:」開頭、離開碼 2、治理帳走 `_anchor_blocked` 與 `_append_governance_log`,都跟鄰居一致。
- 不對齊的是推送掛鉤判斷「是否一檔一份」的方式,見 F2。

### 3. 第二種做法:不對齊(F1、F3)
- git 讀取與原子寫檔在主程式端都沿用既有函式(`_lens_git`、`_lens_fork_point`、`_nodehome_cat_blobs`)。
- 入口載入器另抄一份分檔規則,有理由,也有比對測試,不列。
- 驗簽多出一條新路徑,沒有接上既有的掛鉤名單檢查(F1)。
- 切檔程式自己另寫一套列分檔的方式(F3)。

不對齊共 3 條,其中 major 1 條。

## F1 一檔一份的驗簽沒接上既有的掛鉤名單檢查
severity: major
blocking: 是
依據: 第二種做法
引句:「mism, more = _anchor_scope_problems(root, scope, good, bad)」

- 單檔模式的驗簽會呼叫 `_anchor_hook_roster`,`scripts/hooks` 底下多出沒登記的檔就擋(file: `scripts/lumos:50597`、`scripts/lumos:50710`)。
- 新的 `_anchor_split_problems` 是另一條驗簽路徑,沒有呼叫它(file: `scripts/lumos:48000`)。`_anchor_scope_problems` 只看 `ANCHOR_FILES`、分檔與已簽過的檔。
- 結果是同一個指令在兩種模式下查的東西不一樣。
- 計劃範圍 5 明寫「掛鉤資料夾的『登記名單要等於實際檔案』照舊,墓碑不算登記」,程式沒有做到。
- 重現(在 `--shared` 複本、HEAD 3f5c35397):
  1. `anchor verify` 回「17 個…都一致」,rc 0。
  2. 新增 `scripts/hooks/post-merge`,內容兩行 shell。
  3. 再跑 `anchor verify`,輸出相同,rc 0。
- 這也違反本次變更「防竄改不可比拆之前弱」的目標。
- 改法方向:讓一檔一份路徑也呼叫 `_anchor_hook_roster`,傳入 `{"anchors": _anchor_registered(root)}`。

## F2 推送掛鉤用另一套條件判斷是否一檔一份
severity: minor
blocking: 否
依據: 命名與錯誤處理
引句:「[[ ! -d "$REPO_ROOT/governance/anchors" ]] || _BASELINE="governance/anchor-baseline.json governance/anchors"」

- 主程式 `_anchor_is_split` 明寫「資料夾那條只認工具鏈 repo」,另外也認版本 2 的清單檔(file: `scripts/lumos:47833`)。
- 同一支掛鉤判工具鏈本體的既有寫法是 `-d "$REPO_ROOT/skills/lumos-project-notes"`(file: `scripts/hooks/pre-push:420`、`:1080`)。
- 新增的兩處只看 `-d governance/anchors`(file: `scripts/hooks/pre-push:480`、`:498`)。
- 消費專案若剛好有同名資料夾,掛鉤會把它當簽名檔:裡面有未提交檔就以「簽名檔改過了但沒提交」擋推送,驗簽失敗訊息也改印 `python3.14 scripts/lumos`。主程式對同一個專案判的是單檔模式。
- 這條是讀碼推得,沒有實跑掛鉤。

## F3 切檔程式與挑測試自己另一套列分檔的方式
severity: minor
blocking: 否
依據: 第二種做法
引句:「for p in sorted((root / PARTS).glob("test_*.py")):」

- 主程式已有 `_suite_part_rels`,docstring 寫明「組單檔包與驗簽共用」,遇到捷徑或不認得的檔名會丟錯(file: `scripts/lumos:45485`)。
- `suite_split.suite_at` 讀工作目錄時改用 `glob("test_*.py")`,不套那套規則(file: `scripts/suite_split.py:166`)。
- `_keys_suite_select` 同樣用 glob(file: `scripts/test_lumos.py:119`)。
- 獨立腳本的既有做法是載入主程式沿用,註解寫「用它那一份,不另寫」(file: `scripts/push_queue.py:39-46`)。
- 入口載入器「啟動時不能依賴主程式」的理由不適用於切檔程式。
- ⚠ 切檔程式是搬移用工具,後果限於 `verify`、`carry` 看到的檔集合可能跟載入器不同。要不要升為兩套做法,交編排者判。

## 固定席

- **code-loop守衛main-direct盲區**:`pre-push` 的差異只動裁判簽名與簽名檔未提交那一段,沒碰 main 直推的代碼審判定。
- **anchor-integrity**:受影響,見 F1。刻意不簽 `scripts/lumos` 本體、消費專案清單取交集這兩條照舊。
- **lumos-cli-lifecycle(re-inject 只覆蓋 sentinel 之間)**:`_vendor_toolchain` 仍照原樣呼叫 `_reinject_all`,差異沒改 re-inject 的程式。
- **測試執行器**:執行與列出仍照函式名排序。分檔在入口命名空間載入。本席沒跑分片或分檔測試。
- **bound-tests-gate(綁定測試逐支真跑)**:差異沒改 code-loop check 的判定。分檔資料夾目前不存在,搬移後能否找到綁定測試,本席沒驗。
- **guard-kill(rc 優先序、--json 單行)**:`scripts/lumos` 的差異沒改 guard kill 的程式。
- **lumos-cli-read(search 預設排除 superseded)**:差異沒改 search。
- **pitfalls-code-loop**:`_BOOKKEEPING_DIRS` 與 `_DOCS_ONLY_NEVER` 各加 `governance/anchors/`,沿用既有的常數,沒有另立清單。
- **其餘只列名的節點**:未逐篇開讀。
- **新增殘留逐條答**:審材沒有改 `governance/residual-index.json` 或 `docs/.governance-log.jsonl`。新增的 `docs/.ledger/governance` 行,只看各行開頭 300 字,是 spec-gate、design-loop、anchor-approve、anchor、code-loop 表態,沒看到 `residual-ask` 列。因此沒有可對照的換號重問或第二代理。

本席的臨時複本已用指定的字面指令刪除,repo 沒有改動。
