severity: clean

沒有 finding。資源鏡頭的四個子問題,逐 hunk 讀完後都找不到能舉出具體失敗場景的洞。

## 本席驗過的事實(資源鏡頭)

1. **子程序**:這份 diff 新增的子程序只有 `_install_project_hint` 的一次 `git rev-parse --show-toplevel`。
   - 引句:`top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=str(cwd), capture_output=True,`
   - 它帶 `timeout=10`,外層 `except Exception` 吞掉 `TimeoutExpired` 和 `UnicodeDecodeError`,回 None。
   - `subprocess.run` 在逾時與 Ctrl-C 時會自己收掉子程序,所以不會殘留孤兒。
   - 其餘新增路徑(`_project_wire_cmd`、`_print_vendored_copy`、`_anchor_files_for`、`_enforcement_root`、`_nodehome_is_skeleton`)都不開子程序。
   - `init --force` 帶起 vendor 的路徑沒有新增子程序,這次只改了印出的文字。
2. **時間預算**:install 結尾的提示在 `/private/tmp/…/proj`(新 git 專案)實測 0.017 秒。
   - enforcement 的 `_project_wire_cmd` 只在 `active < total` 時才呼叫,內容是一次 `docs/` 的 `iterdir` 加兩次 `is_file`。
   - `_stack_ext_counts` 只在每個已知副檔名的檔上多一次 `endswith`,同一個 `os.walk` 沒有多走。
   - `_nodehome_is_skeleton` 只對「這次新建、能當家的 Systems 節點」解析一次 frontmatter。對正文它用 `all()` 逐行短路,遇到第一個非標題行就停。
   - 沒有一次讀整份大檔的新增程式,也沒有熱路徑上的重複工作。
3. **新測試的實際耗時**:用 `python3.14 scripts/test_lumos.py -k <名稱>` 逐支量,數字含約 3.8 秒的啟動基線。
   - `t_install_hints_init_in_uninit_repo` 5.9 秒
   - `t_enforcement_suggestion_follows_each_condition` 5.8 秒
   - `t_wire_suggestion_actually_wires_half_project` 10.9 秒
   - `t_vendor_message_first_init_vs_refill` 3.8 秒
   - `t_newsys_skeleton_exemption_only_new_and_empty` 12.4 秒
   - `t_doctor_stack_skips_gradle_build_scripts` 4.3 秒
   - `t_lint_new_no_config_says_nothing_machine_checked` 5.1 秒
   - `t_anchor_consumer_skips_toolchain_only_files` 4.0 秒
   - 8 支全部通過,扣掉基線後合計增加約 35 秒,不構成明顯拖慢。
   - 這些測試裡的 `subprocess.run` 沒有帶 `timeout`,用 `mkdtemp(prefix="gctl-inst-…")` 建的暫存也沒有自己刪。這兩點跟鄰近測試的寫法一致(例如 `_nh_repo`),暫存由測試台的 `gctl-run-*` 隔離與清理,所以不列 finding。
4. **殘留檢查**:跑完測試與手動重現後,`/tmp/gctl-*` 與 `$TMPDIR/gctl-*` 都沒有留下東西。

## 三問

**① 原問題的修復效果有何行為證據?**
- claim:沒接上的 git 專案跑 `install`,結尾會提示 `lumos init`。
- input:新建的空 git 專案,`HOME` 指到暫存目錄,`install --force`。
- expected:stderr 有「還沒接上」和一行 `lumos init`。
- case_source:`t_install_hints_init_in_uninit_repo`。
- 修前(ef8f2072)的命令與結果:`python3.14 <before>/scripts/lumos install --force`,輸出「還沒接上(…proj):install 只裝機器層…」加 `lumos init`。
- 修後(2f7378c2)的命令與結果:同一命令,輸出「還沒接上(…proj,沒有圖譜):…」加 `lumos init`。
- comparison/attribution:修前版本已經有這個提示,這輪 diff 對這個案例只多了「缺什麼」的原因文字(`,沒有圖譜`)。歸因:有證據的修復(僅限原因文字);「提示本身」不是這輪新增的行為。

**② 修補處的正常、錯誤、相鄰呼叫路徑是否仍成立?**
- 正常路徑:已接上的專案不印提示、非 git 目錄不印提示,這兩個前提由同一支測試覆蓋,測試通過。
- 錯誤路徑:git 逾時或解碼失敗回 None,install 本身不受影響。
- 相鄰路徑:enforcement 改用共用的 `_project_wire_cmd`,其餘情況維持 `install --force`,這兩點各有對應測試且通過。
- 未獨立驗證:Windows 路徑、`install` 在真實家目錄下的行為。

**③ 新發現的同一案例在修前、修後各是什麼結果?**
- 沒有新發現,沒有需要對照的案例。

## 圖譜鏡頭(固定席逐條)

- `lumos-cli-lifecycle` 的 ★INVARIANT★:re-inject 只覆蓋 sentinel 之間的內容,sentinel 之外要 byte-equal。
  - 這份 diff 沒碰 `_reinject_all` 或 sentinel 邏輯。
  - 它在 `_vendor_toolchain` 只改了 `healed` 迴圈的記帳和那一行印出的文字,然後照舊呼叫 `_reinject_all`。
  - 不影響。
- `lumos-cli-read` 的 ★INVARIANT★:search 的 superseded 過濾。diff 沒碰 search。不影響。
- `bound-tests-gate` 的 ★INVARIANT★:有綁定測試時 code-loop check 逐支真跑。diff 沒碰閘本身。不影響。
- `guard-kill` 的兩條 ★INVARIANT★(rc 優先序、`--json` 輸出純度):diff 沒碰 guard kill。不影響。
- `design-loop` 的 ★INVARIANT★:處置閘第五步,針對設計審的審材格式與條款綁定測試。diff 沒碰這個閘。不影響。
- `pitfalls-code-loop`、`loop-convergence-recording`、`reversibility-governance-ledger` 這幾個 ★RISK★ 節點:diff 只有 `pitfalls-code-loop.md` 的文件改動,程式沒有碰它們管的路徑。
- 超出上限、只列名的節點:沒有讀。

## manifest

- 依你的說明,只有 `scripts/lumos` 整檔既有的 ruff 告警,`lumos lint-new` 的 ruff 類別機械已查,本席不報。
- 表態記錄中,`py-eventloop` 與 `py-parallel` 的 na 成立:新增程式沒有 async 或並行。
- `py-external` 說的「ast-grep 子程序已帶逾時上限」不是這份 diff 新增的。這份 diff 新增的外部呼叫是上面那一次 `git rev-parse`,也帶 `timeout=10`。

## 未驗範圍

- 沒有在大型 monorepo 上實測 `_stack_ext_counts`、提交前掛鉤與 install 的牆鐘時間。
- 沒有跑 doctor 全量。
- 沒有逐支做變異檢查。
- 沒有檢查 Issues 與 Systems 等文件 hunk 的文字是否與程式一致。
- 這不是整體無回歸保證。

臨時目錄 `/tmp/lumos-seat-work/code-新專案接入修補/資源-sonnet` 已照指定的整行指令刪除。

總結:最高等級 clean
