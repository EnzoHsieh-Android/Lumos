severity: minor

1. 取 git 根的讀法在同一檔裡出現兩種修剪方式
severity: minor
blocking: 否
引句:「                                            text=True, errors="strict", stderr=subprocess.DEVNULL).rstrip("\n"))」
對照佐證:新碼 `scripts/lumos:39309`(cmd_bootstrap 取根只去結尾換行);`scripts/lumos:36572`(新增的 `_install_project_hint` 同樣只去換行);既有鄰居 `scripts/lumos:39383`(cmd_init)、`scripts/lumos:36670`(cmd_teardown)、`scripts/lumos:36737`(cmd_deinit)都用 `.strip()`
說明:這版把兩處改成 `rstrip("\n")`,其他至少三處同類讀法沒動。目錄名以空白結尾時,bootstrap 判的是帶空白的根,它第 3 步呼叫的 `cmd_init` 卻重新讀出被 strip 掉空白的另一個目錄。⚠ 這算「同一技巧的修剪差異」還是「另一種取根讀法」,請編排者裁。我判 minor,因為結構(rev-parse、嚴格解碼、`Path(...)`)一致。

2. 「冒號後沒寫字的空前綴」判法又複製了一份
severity: minor
blocking: 否
引句:「            if line.startswith("RULE:") and line[len("RULE:"):].strip():」
對照佐證:新碼 `scripts/lumos:54142`(`_ns_tag_hints_collect` 就地判)與 `scripts/lumos:52605`(`_nodehome_is_skeleton` 的 `SYMBOL_RE.match` 加冒號後 strip);既有鄰居 `scripts/lumos:5158`(`context_marker_warnings` 的同一判法,結構一致)
說明:新碼的註解都寫「跟 lint 那條路同一判法」。實際上這個判法沒有抽成共用函式,是照抄表達式,現在有三份。沒有已存在的共用輔助可以不用,所以只算命名與抽象不一致,不算第二種做法。

**一、分層與依賴方向**
- `_project_wire_cmd` 放在 `cmd_install` 旁邊的模組層級。呼叫它的有 `_install_project_hint`、`cmd_bootstrap`、`cmd_enforcement`。它往下只呼叫 `_vault_in`(`scripts/lumos:39450`),方向跟鄰居一樣。
- `_anchor_files_for` 往下呼叫既有的 `_is_toolchain_repo`(`scripts/lumos:37515`),並與 `_VENDORED_ALL`(`scripts/lumos:37429`)取交集。判工具鏈 repo 的方式沿用既有做法,沒有跨層直呼。
- `_print_vendored_copy` 從 `_vendor_toolchain` 抽出,只負責印訊息。
- `_enforcement_root` 是從 `enforcement_status` 內聯迴圈抽出來的。它和 `_anchor_repo_root`(`scripts/lumos:39519`)是兩份「從 cwd 向上找 .git」,但這份重複在原碼就有,這次只是抽出,不是新增,所以不列 finding。
- 開場掛鉤的提醒文字把「無圖譜用 init、有圖譜缺工具檔用 init --force」寫死成散文。掛鉤是獨立檔、不能 import 主程式,這是既有的複本加守衛設計,所以不算跨層直呼。

**二、命名與錯誤處理**
- 命名:`_xxx` 私有函式、`_hint`/`_cmd`/`_why` 區域名,都跟鄰居一致。
- 出口消毒:所有新印路徑和圖譜名的地方都用 `_kill_esc(..., hidden=True, wide=True)`。這跟 `scripts/lumos:8533`、`15449`、`40966` 同一組參數。
- 輸出管道:install 結尾提示走 stderr,跟同函式的 PATH 提醒同管道。bootstrap 中間態仍走 stderr。enforcement 建議仍走 stdout。三處都沿用原管道。
- 退出碼:提示不改 install 的 rc;`except OSError`、`except Exception` 只回 None。這是「只是提示」的既有降級慣例。
- 路徑正規化:bootstrap 的 `.expanduser().resolve()` 比 `_lumos_src`(`scripts/lumos:37308`,只有 expanduser)多一步。它與 `find_vault` 的 `.resolve()` 同向,且 bootstrap 本來就自己算 home,不經 `_lumos_src`,所以不列 finding。
- 取 git 根:見 finding 1。

**三、第二種做法**
- 「專案接上了沒」:這份 diff 沒有新增並存的判準。bootstrap 原本用 `merge-claude-settings.py` 判,現在改為與 install、enforcement 共用 `_project_wire_cmd`,是收斂不是分歧。`_vendored_state` 判的是「哪些工具檔原封不動」,用途不同,不並存。
- 取 git 根、路徑正規化:見上。
- 空前綴判法:見 finding 2。
- 測試輔助:新測試沿用 `_bootstrap_run`、`_enforcement_fixture`、`_upd_dry_fixture`、`_load_lumos`/`_load_lumos_inproc`、`_SrcOnly`。沒有另起一套。

表態記錄 py-* 五題全答 na,我對照 diff 沒有發現與 async、外呼相關的新碼,答案成立。沒有與既有做法不一致卻被答成 satisfied 的題。

不對齊共 2 條,其中 major 0 條
總結:最高等級 minor
