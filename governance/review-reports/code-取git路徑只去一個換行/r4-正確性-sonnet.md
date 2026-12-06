severity: minor

這份審查只找到兩條 minor,沒有 blocker 或 major。
- 四支掛鉤與 `impact-hook.py` 的 `_common` 取根都對了。
- `_wt_changed_nofilter` 兩份複本一字不差。
- 守衛對 repo 真檔 0 筆,能抓到上一輪(修前 `fcc5be04b`)漏掉的條件式綁定。

## Findings

### F1 重新發現 `mods/claude/lumos-ledger/hooks/register.ts:138` 取 git 路徑仍會吃掉結尾換行,筆記卻寫「一律只去一個換行」
severity: minor
blocking: 否
引句:「輸出一律只去 git 加的那一個換行,連目前結尾固定是 .git 或狀態檔名」
file: `mods/claude/lumos-ledger/hooks/register.ts:138`

這是 repo 裡真實存在、守衛看不到的取用點,筆記的已知漏洞清單也沒列它。

- **輸入:** 目錄名 `h\n`(以換行結尾)的 repo。
- **執行路徑:** 這支 TS 一次問 `rev-parse --path-format=absolute --show-toplevel --git-common-dir`,再用 `r.stdout.trim().split('\n').map(s => s.trim())` 拆成兩個值。
- **實測:** 我拿 git 真實輸出跑 node,得到 `top=".../h"`、`common=""`,`!common` 成立,判成 `temp`,事件帳靜默不寫。
- **空白結尾:** 目錄名 `h `(以空白結尾)時 `top` 被修成 `.../h`,但 `common` 是 `.../h /.git`,於是 `main !== top`,同一個根被當成另一個工作樹。
- **為什麼守衛看不到:** 守衛只掃 `scripts/lumos` 與 `hooks/claude/*.py`。兩個值同一行輸出、值本身又可含換行,所以這裡不能只套用「只去一個換行」,要拆成兩次呼叫。
- **歸因:** 有證據的原有漏查。修前修後這支檔都沒動,這次也沒讓它更壞。
- **建議處置:** 筆記補一條已知漏洞,或把 WHY 的「一律」改成「Python 端」。

### F2 守衛誤報:`_git_line` 已處理過的路徑,後續再 `.strip()` 仍被點到
severity: minor
blocking: 否
引句:「return isinstance(n, _ast.Call) and any(isinstance(a, _ast.Constant) and a.value in _GIT_PATH_FLAGS」

`_gp_flag_call` 把「引數子樹裡任何位置有旗標字面」的呼叫都當成來源。這包含 `_git_line(run([... "--show-toplevel"]).stdout)` 這種已經走對寫法的外層呼叫,也就是 repo 現有的 `Path(_git_line(subprocess.check_output([... "--show-toplevel"])))` 寫法。

這跟 `_gp_children` 文件寫的「一般函式呼叫的回傳值不因參數受污染」自相矛盾。

- **輸入(同函式內):**
  - `root = Path(_git_line(run(["git","rev-parse","--show-toplevel"]).stdout))`,接 `(root / "VERSION").read_text().strip()`,守衛點到。
  - 同樣開頭,接 `root.name.strip()`,守衛點到。
  - 同樣開頭,接 `str(root).strip()`,守衛點到。
  - 單獨一行 `_git_line(run([... "--show-toplevel"]).stdout).split("/")[-1].strip()` 也點到。
- **對照:** 兩步寫法 `r = run(...); root = Path(_git_line(r.stdout))` 後接同一個 `.read_text().strip()` 放行。
- **後果:** 有人照 repo 慣例寫內聯 `_git_line`,後面對檔案內容或名字做無關的 `.strip()`,測試會紅,而且訊息叫人「改走 `_git_line`」,但他早就改了。
- **目前影響:** repo 真檔 0 筆,只是未來誤報。
- **歸因:**
  - `read_text().strip()` 這型是修復回歸:修前(`fcc5be04b`)放行,修後點到。
  - `.name.strip()` 與 `str(root).strip()` 兩型是原有:修前就點到。
- **建議處置:** `_gp_flag_call` 只算「旗標出現在 argv 序列」的呼叫,或讓 `_git_line` 納入 `_gp_children` 的安全函式。

## 第 4 點 a/b/c

### a. 四支掛鉤取根與 impact-hook 的 `_common`

我用 python 真造目錄名含換行或空白的 repo,在 `sub` 子目錄載入各掛鉤跑取根函式,對照修前 `2263c81cf`。

| 目錄名 | 修前 | 修後(`2bcc74d84`) |
|---|---|---|
| `plain`、` lead`(前導空白) | 四支都對 | 四支都對 |
| `h\n` | 四支都錯(吃成 `h`) | 四支都對 |
| `h\n\n` | 四支都錯 | 四支都對 |
| `h `(空白結尾) | 開場提醒、CI、觀測紀錄三支錯,收工點名對(因它原本是 `rstrip("\n")`) | 四支都對 |
| `h \n` | 四支都錯 | 四支都對 |
| `h\n `(換行後接空白) | 開場提醒、CI、觀測紀錄三支錯,收工點名對 | 四支都對 |

- **非 git 目錄:** 開場提醒、CI、觀測紀錄回 `None`。收工點名回 cwd,這是設計,修前修後一樣。
- **git 失敗:** `GIT_DIR=/nonexistent` 時三支回 `None`,收工點名回 cwd;bare repo 的情況相同。
- **impact-hook 的 `_common`:** 我造了 `b`、`b `、`c`、`c\n\n` 四個裸庫。
  - 修前:`b ` 與 `b` 被當成同一個 repo,`c\n\n` 與 `c` 同樣被混。
  - 修後:同庫工作樹認得出,不同庫回 `None`。
- **CR 結尾(`c\r`):** 修後仍錯。這符合筆記說的另開 `Issues/取git路徑文字模式吃掉CR`,不是這次回歸。

我另外做了變異驗證,在我自己的臨時 clone(`2bcc74d84`)改壞後跑 `-k hooks_git_root`:
- 四支各改成 `strip` 或 `rstrip("\n")`:行為測試全部翻紅。
- impact 的 `_common` 改成 `strip`:`t_impact_hook_sibling_worktree_common_dir_keeps_trailing_newline` 翻紅。
- 只把 `lumos-entry-hook.py` 改成 `removesuffix("\n").rstrip(" ")`(只吃空白):行為測試仍綠,但結構守衛 `t_git_toplevel_keeps_dir_name_trailing_newline` 翻紅,所以有守住。

### b. `_wt_changed_nofilter` 兩份複本

- 我用 ast 取出兩份全文比對:`True`,各 6536 字元。
- `-k nofilter_verbatim` 7 項全綠。
- 守衛測試 `t_lwt_r3_nofilter_verbatim` 比的是兩支檔各自的 `_wt_changed_nofilter` 原始碼片段(含說明字串)是否完全相同,另查每支檔恰好一個定義、沒有改綁,以及掛鉤沒呼叫 `status`。
- 只改一份會紅:我把 `scripts/lumos` 那份改成 `rstrip(b"\n")`,結構守衛翻紅。
- repo 內沒有第三份複本(`git grep "def _wt_changed_nofilter"` 只有這兩處)。
- `--git-path index` 輸出結尾固定是 `index`,`rstrip` 與 `removesuffix` 實際沒有行為差,所以這一處只靠結構守衛。

### c. 守衛 `_git_path_strip_sites` 的召回與誤報

**repo 真檔:** 我逐一核對 `scripts/lumos` 與 `scripts/hooks/claude/*.py` 的 `rev-parse` 路徑旗標取用點,另用自寫 ast 掃閉包(巢狀函式或 lambda 讀外層受污染名字再 strip)與「`return` 帶旗標呼叫」兩類。
- 沒有守衛放行的真漏網點。
- 僅 `bypass-ask-hook.py` 的 `_git_out`(包裝函式內 strip)與 `scenario_probe.py`,兩者筆記已標明。
- `scripts/lumos:60877` 的 `--git-dir` 是全域選項,不是取路徑。

**真實漏網取用點(非 Python):** `mods/claude/lumos-ledger/hooks/register.ts:138`,見 F1。

**假想寫法(repo 裡不存在,僅記錄召回邊界):**
- 守衛漏掉:
  - `str.strip(r.stdout)`、`.partition`、無條件 `[:-1]`
  - `re.sub`、`.format(...).strip()`
  - 旗標放在常數或 list 變數再傳(`FLAG`、`args`、`cmd`)
  - 旗標以關鍵字傳入(`cmd=[...]`)
  - `with Popen(...)`、`+=` 累加
  - 跨函式回傳再 strip(helper 回 stdout,呼叫端 strip)
  - 閉包、lambda 讀外層變數
  - `self.x`、`class` 頂層語句
  - 條件式重綁成別的查詢後再 strip
  - `--show-cdup`
- 守衛抓得到:
  - 單雙引號旗標、`-C` 加 `text=True`、`--path-format` 各排列(判斷與旗標位置無關)
  - walrus、`try`/`with` 內外、`async`、`await`
  - 方法內綁定
  - `check_output` 直接接 strip
  - `os.fsdecode`、`str`、`Path` 包裝
  - 先存別名再 strip、f-string、`decode().strip()`、dict 值取出
- 變異驗證(把 `_events_root` 的 `_git_line` 換成下列寫法,跑 `-k git_toplevel_keeps`):`[:-1]`、`str.strip(x)`、`partition` 三種全綠。其中 `[:-1]` 對 git 輸出等價,另兩種是假想漏網。

**守衛自身紅綠案例的殺傷力:** 我在臨時 clone 的 `test_lumos.py` 對 12 個守衛內部函式各改壞一次,跑 `-k git_path_strip_guard`:
- 10 支翻紅:
  - `_gp_splits_path` 恆真、`_gp_pruned` 恆假
  - `_gp_children` 不做安全函式假設
  - `_gp_name_tainted` 改取第一次綁定、`_gp_node_binds` 拿掉 `With`、`_GIT_PATH_STRIPLIKE` 去掉 `split`
  - `_gp_assign_binds` 元組配對關掉、`_gp_own` 進巢狀函式
  - `_GP_WRAPPERS` 清空、`--git-path` 從旗標集合拿掉
- 1 支以例外收場:`NamedExpr` 拿掉後 `AttributeError`,算紅。
- 1 支全綠:`lstrip` 從 `_GIT_PATH_STRIPLIKE` 拿掉。原因是沒有 `lstrip` 的案例,對 repo 真檔無影響,所以不單獨報。

**效能:** 掃整份 `scripts/lumos` 約 6.7 秒。我造的最壞輸入(3000 個串接綁定)約 1.5 秒,200 層括號巢狀約 0 秒,都沒有爆炸。

## 修補鏡頭(修前 `fcc5be04b` 對修後 `2bcc74d84`)

- **G1 repair:** 條件式綁定(`r = _lens_git(..., "--show-toplevel") if parts else None`,接 `Path(_git_line(r.stdout))`)改回 `strip`。
  - 同一個改壞(`scripts/lumos` 那兩處 `root = Path(...)` 改成 `r.stdout.strip()`):
    - 修前 `-k git_toplevel_keeps`:`12 passed, 0 failed`,守衛漏掉。
    - 修後:`11 passed, 1 failed`,點到 `lumos:76304`。
  - 修復有效。
- **preserve:**
  - 原有紅綠案例全綠。
  - 對真檔 0 筆。
  - 行為測試 `-k hooks_git_root`(5 項)、`-k sibling_worktree_common_dir`(4 項)、`-k git_path_strip_guard`(36 項)、`-k nofilter_verbatim`(7 項)、`-k git_toplevel_keeps`(12 項)全綠。
- **新發現的歸因:** F2 的 `read_text().strip()` 型是修復造成的新誤報;其餘 F1、F2 的 `.name` 型是原有。

## 筆記核對

- **`Issues/shell掛鉤取git根吃掉結尾換行` 列的七支:** 與 grep 全 repo 的 `$(git rev-parse --show-toplevel)` 完全相符,無漏列。
  - 七支是 `scripts/hooks/{pre-push,pre-commit,post-commit}`、`slim/hooks/{pre-commit,post-commit}`、`scripts/fetch-notesmd.sh`、`scripts/graph-rename.sh`。
  - 範圍外的 `mods/claude/lumos-ledger/hooks/register.ts` 是 TypeScript,見 F1。
- **症狀實測屬實:** 我在 `h\n` 目錄用 bash 跑取根兩行,`cd` 報找不到目錄、`CD_FAIL rc=1`,pre-push、pre-commit、post-commit 的 `|| exit 0` 因此會放行。
- **`lint`:** 這次動到的六篇筆記 `lumos lint` 全部 0 問題。
- **`Systems/lumos-cli-lifecycle` 的 WHY 行:** 列的旗標少了守衛也認的 `--git-dir`、`--show-superproject-working-tree`,屬措辭精度,不報。「一律」一詞見 F1。

## 圖譜固定席

- **`Systems/掛鉤存活事件`、`CI回流開場提醒`、`改檔前推播`、`graph-sync-coverage`、`codex-harness`:** 不影響。
  - 這次只把取根改成 `removesuffix("\n")`,保留回傳形狀與失敗退法。
  - 非 git 回 `None` 與 git 失敗退回 cwd,我實測修前修後一致。
- **`Systems/lumos-cli-lifecycle` ★INVARIANT★(re-inject):** 不影響。diff 沒碰 re-inject,`-k reinject_preserves_outside` 3 項全綠。
- **`Systems/lumos-cli-read` ★INVARIANT★(search 排除 superseded):** 不影響。diff 沒碰 search。
- **`Systems/測試假綠形態` ★INVARIANT★(還原翻紅釘須配前置斷言):** 新增的 `t_hooks_git_root_keeps_dir_name_trailing_newline` 與 `t_impact_hook_sibling_worktree_common_dir_keeps_trailing_newline` 都有 `★前置★`,證明現場成立。我拿它們做變異驗證,改壞會紅,符合這條。
- **殘留段:** 派工詞標註「算不出來」。我沒讀 `governance/residual-index.json` 與治理帳,所以沒有逐條核對殘留問答的編號與改字,這部分未驗,請編排者另核。

## manifest

這次只有 py 效能檢核通用題,沒有命中位置,併發類題目判範圍外,標誤報。

## 角色卡

**be-api-compat(對外相容):** 掛鉤與 CLI 對外簽名沒有改,`_git_line` 與各 hook 函式回傳型別不變。只有行為差:目錄名以換行或空白結尾時,根不再被吃字。舊版 App 與外部服務不讀這些內部函式,無相容風險。

**be-authz(授權):** 沒有新增端點或授權檢查。沒有授權面的變更。

## 未驗範圍

- 我沒跑全套測試,只跑了上述 `-k` 子集。
- 我沒驗 Windows 與 CRLF 輸出路徑。
- 我沒驗 shell 掛鉤的哨兵修法,因為該筆記明確延後。
- 我沒讀 `governance/residual-index.json` 與治理帳。

## 留下的 `gctl-run-*` 現場

這些都是我的變異驗證造成測試轉紅而留下的,都在 `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下。我沒刪,交編排者處理。

- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-tigptj1c`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-42p_pqo7`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-hstkhw2p`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-xcrj12i2`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-qmk0tt7i`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-tz6bad1n`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-hb9vru39`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-eiqoc0vn`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-sto2h_ik`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-6eefv7ft`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-yp6_ni5y`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-hrpkixj4`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-c4qs8pni`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-z9frq0c0`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-q4etqyd0`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-h_jsi3kr`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-m8ycnt9c`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-2gsug_o1`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-e3j6kea6`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-qjkzc649`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-wel4oe4s`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-8d6bzrli`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-8na5duqa`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-1joqd1ye`

同一時段該目錄還有別的 `gctl-run-*`(如 `nx5bty8q`、`bysd9dlk`、`z4m8c_rx`、`v1l_tpw7`、`vid9f24t`、`7pzbqra7`)。我確認過通過的 `-k` 子集不會留現場,所以這幾個不是我留的,我沒碰。

我的臨時目錄已用派工詞給的字面指令刪除。

全份最高:minor
