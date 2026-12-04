severity: clean

總結:本報告最高等級 clean。沒有 finding。沒有可翻紅的缺陷,也沒有一條能附逐字引句的疑慮,所以不列 F 條目。下面是已驗主張與未驗範圍。

## 已驗主張的證據

環境:都在 `/Users/enzo/harness/lumos-wire-nits`,HEAD 為 eefd42a1。

**C1:`_project_wire_cmd` 多判 scripts/hooks,補缺法後判準真的翻成已接上**
- claim:缺 scripts/hooks、缺 CLAUDE.md、缺 scripts/lumos 的專案,照 `lumos init --force` 做完後都翻成已接上。
- input:各建一個有圖譜的 git repo,各缺其中一項,用 `LUMOS_HOME=<repo> python3.14 scripts/lumos init --force --no-pull`,HOME 指到假家目錄。
- expected:修前回 `(init --force, 缺什麼)`,修後回 `(None, "")`。
- case_source:自建,不是作者的案例。
- before:三種缺法都回 `('lumos init --force', '沒有掛鉤目錄 scripts/hooks')`、`('lumos init --force', '沒有 CLAUDE.md')`、`('lumos init --force', '沒有工具檔 scripts/lumos')`。
- after:三種都是 init rc=0,之後判準回 `(None, '')`,scripts/hooks 下確實長出 claude、pre-commit、post-commit。
- 歸因:不涉及修補前後差異,只驗新判準與建議指令是否一致。

**呼叫者逐一走過**
- `_project_wire_cmd` 一共四個呼叫點:`_install_project_hint`、`cmd_bootstrap` 的分流、bootstrap auto-init 後的完整性檢查、`cmd_enforcement`。
- 舊判準守住的情況在新判準下不變:
  - 已接上專案:三樣齊(含 hooks)仍回 `(None, "")`。
  - 獨立圖譜 repo:`vault == root` 仍早退。
  - 中間態:仍只提示、不自動動。
  - 只建圖譜的 `init --no-hooks` 專案:缺 scripts/lumos,仍回 `init --force`。
- 新舊互讀:舊版已接上但沒有 scripts/hooks 的專案,升級後變成「建議 init --force」,而 init --force 實測能補回。這是文件寫明的刻意改變。
- auto-init 路徑:無圖譜的新專案先跑 `cmd_init`,它走 `_vendor_toolchain`,會複製掛鉤檔、建出 scripts/hooks,所以完整性檢查不會誤判失敗。

**C2:`_git_line` 取用點改寫語意不變**
- 改前改後逐處比對,都是 `r.stdout` 文字模式(`_lens_git`、`_testmap_git`、`subprocess` 的 `text=True`)。`_git_toplevel` 那處是位元組,`_git_line` 兩種都收。
- stdout 不會是 None,`cmd_spec_freeze` 有 `or ""` 兜底。
- 判空改成對「去一個換行後」判,對單獨 `"\n"` 得 `""`,行為正確。
- 新版比舊版 strip 少吃的是目錄名本身的結尾空白或換行,這正是修補目的。
- 目錄名結尾兩個換行時 git 印 `p\n\n`,新版回 `p\n`。
- deinit、teardown 的根不會再算成不存在的路徑,刪除範圍不會比舊版大。
- 漏改檢查:scripts/lumos 所有 `--show-toplevel` 取用點都已走 `_git_line`。其餘 strip 的是 `--git-common-dir`(`_events_root`)與 `--git-path`、`--show-prefix`(`cmd_spec_freeze` 的 `rstrip("\n")`),輸出結尾固定是 `.git`、檔名或 `/`,與只去一個換行結果相同。這些已記在新議題裡,屬延後,不另報。

**C3:`_wt_changed_nofilter` 兩份一字不差,語意與 `_git_line` 一致**
- `python3.14 scripts/test_lumos.py -k lwt_r3_nofilter` 回 21 passed、0 failed,含 `t_lwt_r3_nofilter_verbatim`。
- 手寫去尾 `t[:-1] if t.endswith(b"\n") else t` 與 `_git_line` 的位元組分支語意相同。

**C4:新增測試抓得到錯(改壞實驗,在 `--shared` 複本上做)**
- 拿掉 `_project_wire_cmd` 的 scripts/hooks 判斷:`t_wire_judgment_counts_missing_hooks_dir` 4 條斷言翻紅,包含 `hooksPath='scripts/hooks'`,也就是修前會設到不存在目錄的行為。
- 把 `_git_line` 改成 `out.strip()`:`t_git_toplevel_keeps_dir_name_trailing_newline` 9 條斷言翻紅,涵蓋 install 提示誤報、init 在旁邊長出另一棵、deinit 說未安裝、teardown 沒擋、bootstrap 沒接 hooks。
- 在 repo 根跑的測試(只用 -k,全綠):
  - `-k wire`:127 passed。
  - `-k git_toplevel`:12 passed。
  - `-k bootstrap_vendored`:2 passed。
  - `-k enforcement_survives`:2 passed。

## 圖譜固定席與角色卡

- 圖譜固定席:派工附註寫明這次沒有附固定席節點(鏡頭計算超時),不逐條答。
- 角色卡 be-api-compat:沒有對外 API 欄位或協定改動。
- 角色卡 be-authz:沒有端點。
- 文件不一致:新增的〈取git路徑去尾寫法剩餘不一致〉議題寫的「測試只蓋五個指令、結構守衛有縫」與實際相符,不報。

## 修補鏡頭三問
1. 原問題的修復效果:有 C1 與 C4 的行為證據。
2. 修補處的正常、錯誤與相鄰呼叫路徑:已接上、獨立圖譜、中間態、`--no-hooks` 專案、auto-init 都走過。`_wt_changed_nofilter` 逐字複本守衛仍綠。
3. 新發現的同一案例修前修後:無新發現。

## 未驗範圍

- 沒有跑修補前版本(ffe59f32)的對照命令,所以沒有對修補前後做歸因。
- 沒有對 `cmd_spec_freeze`、handoff、dispatch-lens 這些取用點各自跑目錄名結尾換行的行為驗證。這些只靠結構守衛與人工逐處比對。
- 空的 scripts/hooks 目錄(目錄在、裡面沒檔)仍判已接上。這是「目錄存在」判準的既有語意,不是本次引入,沒有具體失敗場景,不報。

清理:已刪我自己跑出來的兩個現場 `gctl-run-mw8o7jbr`、`gctl-run-kuczxz4o`,以及我自己那一層 `/tmp/lumos-seat-work/code-接上判準小毛病/正確性-sonnet`。
- 我是照字面路徑刪,沒有用 `rm -rf` 整行指令的變數寫法。
- 上層目錄有別人的 `base-lumos`、`disp.json`,我沒動。
