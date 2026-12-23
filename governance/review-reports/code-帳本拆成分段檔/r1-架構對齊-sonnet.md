severity: major

**F1. 另寫了一支讀 git 樹的函式,專案已有同功能的 `_ls_tree_items`**
severity: major
blocking: 是
引句:「def _ledger_tree(root, rev, timeout=20):」
依據:
- **新寫法:** `scripts/lumos` 的 `_ledger_tree`(約 2523 行)自己跑 `git ls-tree -r -z --full-tree`,再自己拆出 `{路徑: (模式, 物件編號)}`。
- **既有寫法:** `_ls_tree_items(root, rev, spec, timeout, recursive)`(約 62303 行)做同一件事。`_e2e_fingerprint`、覆蓋快取指紋、`_git_path_precheck` 都走它。
- **專案已有的約束:** `_git_path_precheck` 的說明(約 87851 行)寫明「列樹走既有的 _ls_tree_items(不另寫 ls-tree 解析)」。
- **重現:** 在臨時 clone 載入 `scripts/lumos`,對 HEAD 呼叫 `_ls_tree_items`,spec 給 `_LEDGER_SEG_REL` 加四個 `docs/<舊帳檔>`,鍵用 `os.fsdecode` 轉字串。結果與 `_ledger_tree` 完全相等(各 6 項,`a==b` 為 `True`)。
- **兩支的差異:** 新的這支少了 `--literal-pathspecs`,某一行解析不了時會丟例外,既有那支回 `None`。
- **後果:** 帳本的版本讀取與竄改比對都靠它,接手的人要在兩套解析之間猜。改成呼叫 `_ls_tree_items` 即可。

**F2. `k1_stop_replay.py` 讀帳的入口跟計劃和同批腳本不同**
severity: minor
blocking: 否
引句:「pairs = [("toolchain", _lm._ledger(_HERE.parent.parent.parent / "docs", "canary"))]」
依據:
- **同批其他腳本:** `cd_fix.py`、`ledger_analysis.py`、`replay_weekly.py`、`autonomous-loop.sh` 都走 `run_ledger.merged`,也就是 `lumos ledger cat`。
- **這支:** 直接呼叫主程式的私有函式 `_ledger`。
- **計劃:** 〈帳本拆成分段檔_計劃〉列外部腳本那一行(第 89 行),把 `k1_stop_replay.py` 列在「自己呼叫它(`lumos ledger cat`)」那一組。
- **筆記:** `Systems/分段帳` 也寫「外面的腳本用下面這個指令」。
- **為何只判 minor:** 這支原本就把 `scripts/lumos` 當模組載入(`_lm`),而且最後走的仍是同一個讀取把手。

**F3. 竄改比對自己切行,沒走帳本的切行函式**
severity: minor
blocking: 否
引句:「rows = [Counter(ln.rstrip(b"\r") for ln in _ledger_blank_marks(x, _ledger_mark(name)).split(b"\n") if ln.strip()) for x in blobs]」
依據:
- **既有規則:** `_ledger_lines`(約 29233 行)的說明寫「帳檔切行的唯一規則:只認 `\r\n`、`\n`、`\r`」,並指出只認 `\n` 會把整本 `\r` 行尾的帳當成一行。它收位元組。
- **同一批新碼:** `_LedgerBook.where` 有用 `_ledger_lines`。
- **這裡:** `_ledger_tamper_legacy` 改用 `split(b"\n")` 再 `rstrip(b"\r")`。

**F4. 新函式名跟另一本無關的帳撞名**
severity: minor
blocking: 否
引句:「def _ledger_append_verified(docs_dir, name, rec, key_field, key_value):」
依據:
- **既有的 `_ledger_*`:** `_ledger_append(path, obj)`、`_ledger_read`、`_ledger_fold`(約 42644–42720 行)是連鎖影響(cascade)那本帳,跟四本版控帳無關。
- **新增的:** `_ledger`、`_ledger_append_verified` 等用同一個前綴,指的是四本版控帳。
- **後果:** `_ledger_append` 與 `_ledger_append_verified` 看起來像同一件事的兩個版本,實際寫的是不同的帳。

## 三問

**1. 分層與依賴方向:大致對齊。**
- 新的帳本區放在 `scripts/lumos` 原本的帳檔路徑函式旁邊。
- git 呼叫走 `_lens_git`(`unset` 是擴參數,沒另寫包裝)。批次讀物件走 `_nodehome_cat_blobs`。開檔走 `_regular_own_fd` 加 `_read_fd_capped`。整檔改寫走 `_write_bytes_atomic`。
- 例外是 F1(列樹沒走 `_ls_tree_items`)與 F2(外部腳本入口)。
- 沒看到跨層直呼。

**2. 命名與錯誤處理:大致對齊,命名有 F4。**
- `_LedgerDamaged` 是 `OSError` 子類,原本接「帳讀不到」的地方照舊接得到。
- 訊息沿用「擋下:」「⚠」「✗ <指令>:」的寫法。
- 治理事件走 `_gate_event_or_warn`。
- `_ledger_at` 的回傳狀態比照 `_residual_blob_at`。
- ⚠ 交編排者,不計數:`cmd_ledger` 的 `check` 自己用 `partition("..")` 拆範圍,沒用 `_diff_range_ends`(約 44865 行)。鄰居本身也有多處自己拆(約 2648、88727、108472 行),沒有單一做法可對。

**3. 第二種做法:有。**
- F1 是第二套 ls-tree 解析。
- F3 是帳本區裡第二套切行。
- `recount.py` 與 `review_convergence.py` 只改說明、要人先倒檔再傳入,這是計劃明寫的做法,不算。

**不對齊共 4 條,其中 major 1 條。**

## 讀了哪些
- **細讀:** `scripts/lumos` 的分段帳區整段(約 1980–2850 行)與它借用或對照的既有函式;patch 裡 `governance/` 下的腳本 hunk;`Systems/分段帳` 筆記的 hunk。
- **只掃過:** `scripts/lumos` 其餘呼叫端改動(用 grep 查寫入點與讀取點,沒有逐 hunk 讀完);`test_lumos.py` 與 `test_autonomous_loop.py`;計劃筆記(只 grep 相關行)。
- **沒讀:** 其他圖譜筆記、手冊、帳檔本身的 hunk。

本次沒有跑任何測試。自己的臨時目錄已刪除。

模型 ID:claude-sonnet-5-6
