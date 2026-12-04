severity: major

1. 新增的「請跑 lumos init」提示,在 `init --no-hooks` 或「有圖譜、沒裝工具檔」的專案裡指向一個什麼都不做的指令,每次 `install` 都重印。
severity: major
blocking: 是
引句:「(要另建用 --name <slug>;要在既有 vault 上重裝/更新 hooks 與工具組用 --force,vault 內容不動)」
file: `scripts/lumos:39413`(`cmd_init` 的既有 vault 非 force 分支;提示在 `_install_project_hint` 與 `cmd_enforcement` 新增段,diff 第 36522 與 41688 行附近)
- 判準:`_project_unwired` 的條件是「沒有圖譜,或沒有 vendored 的 `scripts/lumos`」。`cmd_init` 在「既有 vault 且不帶 `--force`」時只刷新 CLAUDE.md 紀律區塊,不 vendor 工具檔,也不裝掛鉤。
- 場景:`init --no-hooks` 是支援的輕量模式,這種專案有圖譜、沒有 `scripts/lumos`,所以一直被判成「沒接上」。測試 `t_install_hints_init_in_uninit_repo` 的「half」案例明確把這種狀態算作還沒接上。
- 我在 clone 裡實測,過程如下:
  - `git init`,再跑 `lumos init --no-hooks --name p1`。
  - 跑 `lumos install --force`,結尾印「⚠ 這個專案還沒接上(…):… 要在專案根跑 lumos init」。
  - 照做跑 `lumos init`,輸出「✓ 此 repo 已有 vault: docs/p1-knowledge」。`scripts/` 目錄仍不存在。
  - 再跑 `lumos install --force`,同一句警告原樣重印。
- `cmd_enforcement` 同樣有問題:同一專案跑 `lumos enforcement`,印「這個專案還沒接上 lumos(沒有圖譜或 CLAUDE.md,專案掛鉤也沒裝)→ lumos init」。照做仍是 no-op,而舊建議 `install --force` 也沒用。
- 正確指令是 `lumos init --force` 或 `lumos update`。照此文字操作會一直繞圈,Issue T1、T2 想解的新手繞路,在這類專案裡沒有解掉。
- 測試只驗「有印那句」,沒驗「那句指的指令真的能讓提示消失」。

沒有其他 finding。

資源鏡頭四問,逐條答:
- **子程序:** 新增的子程序只有 `_install_project_hint` 裡的 `git rev-parse`。它帶 `timeout=10`,逾時和例外都被 `except Exception` 接住並回 None。`subprocess.run` 逾時會殺子程序,沒有孤兒。其餘改動沒有新開子程序。
- **時間預算:** install、enforcement、提交前掛鉤都沒有新增預算。`_vault_in`、`_is_toolchain_repo` 和 `_VENDORED_ALL` 是 frozenset,查詢都是常數級,只在命令尾端做一次。
- **記憶體與熱路徑:**
  - `_stack_ext_counts` 每檔多一次 `endswith`,可忽略。
  - `_nodehome_is_skeleton` 只對「這次新掛了檔、且本身是新建節點」的筆記呼叫,每篇解析一次 frontmatter,不是每個節點都呼叫。
  - `fresh` 檢查最多 `_VENDORED_ALL` 筆 `exists()`,只在 init 與 update 跑一次。
  - 都沒有整檔載入或二次方工作。
- **邊際(不報):** `_install_project_hint(Path.cwd())` 的 `Path.cwd()` 在 try 之外。cwd 被刪掉時,install 的工作做完後才會丟 FileNotFoundError,影響很小。

圖譜鏡頭(可分組摘要):
- `lumos-cli-lifecycle` 的 `★INVARIANT★`(re-inject 只覆蓋 sentinel 之間 body):這份 diff 沒碰 `_reinject_*` 與 sentinel 邏輯。`_vendor_toolchain` 只改了複製迴圈的訊息和分類,reinject 呼叫順序不變,不影響。
- `lumos-cli-read` 的 INVARIANT(search 排除 superseded):沒碰 search,不影響。
- `bound-tests-gate`、`guard-kill`、`design-loop`:沒動對應程式路徑。`lint-new` 的退出碼表 `_LINT_NEW_CLI_RC` 沒改,只多印一行,不影響。
- `pitfalls-code-loop`、`loop-convergence-recording`、`reversibility-governance-ledger`(`★RISK★`):沒有走進其中任何一型。
- 「這次新增的殘留」段:本次派工沒有附,不適用。
- manifest 的 4006 條 `lint:ruff` 是 `scripts/lumos` 既有的告警,這份 diff 沒帶進新的,我沒報。

我另外跑了七組相關測試(`-k t_vendor_message_first_init_vs_refill`、`t_install_hints_init_in_uninit_repo`、`t_enforcement_suggests_init`、`t_newsys`、`t_anchor_consumer`、`t_doctor_stack_skips`、`t_lint_new_no_config`),全綠。這也顯示上面那個行為缺口,測試完全沒抓到。

我的實驗目錄 `/tmp/lumos-seat-work/code-新專案接入修補/資源-sonnet` 已照指定的字面指令刪除。

severity: major
