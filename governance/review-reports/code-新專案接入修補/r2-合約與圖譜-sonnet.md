severity: major

1. bootstrap 的「有圖譜、缺工具檔」提示還叫人跑不帶 `--force` 的 `lumos init`，在同一趟輸出裡跟新提示打架
severity: major
blocking: 是
引句:「跑 `lumos init` 補齊(不自動動)」
file: `scripts/lumos:39316`
失敗場景：
- 在只建了圖譜的 git 專案（`lumos init --no-hooks` 之後）跑 `lumos bootstrap`。
- 步驟 2 的子行程 `install --force` 走新增的 `_install_project_hint`，印出 `lumos init --force`。
- 步驟 3 的中間態分支（`cmd_bootstrap` 的 `elif vault is not None`）卻印「跑 `lumos init` 補齊」。
- 照步驟 3 做，`lumos init` 只回「此 repo 已有 vault …要重裝用 --force」，`scripts/` 還是不存在，原地打轉。
- 這跟本輪修補要消除的循環是同一個，只修了 install 與 enforcement 兩處，bootstrap 沒跟上。

查證：
- 兩版結果相同，這段程式沒被改過。
- 修後：`lumos bootstrap` 在 half 專案輸出依序為「第 14 行 `lumos init --force`」與「第 53 行 `…跑 \`lumos init\` 補齊(不自動動)`」。
- 同一專案再跑 `lumos init --no-pull`，得到「✓ 此 repo 已有 vault: docs/hf-knowledge … 用 --force」，`ls scripts` 回 No such file。

歸因：有證據的原有漏查。程式碼修前也一樣印舊說法，但本輪才有「提示的指令要帶 --force」的新判準，別處沒同步改。

2. 指令手冊 06 還寫「lint-new 退出碼 0 乾淨」，跟本輪新增的 SKILL 步驟 1 直接衝突
severity: major
blocking: 否
引句:「退出碼 1 擋、0 乾淨、3 沒檢查到(不算乾淨)」
file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:14`
失敗場景：
- 三個月後的編排者查指令速查表，讀到「0 乾淨」。
- 沒宣告檢查工具的專案（狀態 no-config）rc 也是 0。
- 他照這句寫派工詞「機械已查、類別席位不報」，那些類別其實沒人檢查，正是 Issue 要防的情況。
- `scripts/lumos:44534` 的 docstring 與 `--help` 寫「乾淨或刻意不查」，沒有誤導。只有這張表是舊說法。

查證：
- 兩版這一行的文字相同（`git diff` 沒動它）。
- 修後 SKILL.md 步驟 1 已改成「那是刻意不查、不是乾淨」。

歸因：有證據的原有漏查，是修補後新冒出的文件矛盾。

3. bootstrap 帶 `--init` 時，子行程 install 印的「還沒接上，要跑 lumos init」緊接著被 bootstrap 自己跑完 init，提示成了雜訊
severity: minor
blocking: 否
引句:「print(_hint, file=sys.stderr)   # ⚠ 開頭的提醒一律走 stderr」
file: `scripts/lumos:36535`
失敗場景：
- 在新 git repo 跑 `lumos bootstrap --init`。
- 輸出第 14 行出現「⚠ 這個專案還沒接上 … lumos init」。
- 接著 `[3/3] 初始化 lumos 專案` 自己跑完 init，最後 `✓ bootstrap 完成`。
- 使用者會以為要再手動補一次。

查證：
- 修前沒有那行提示，是修補新增的。
- 修後輸出如上。

歸因：有證據的修復回歸，不過只是干擾，不影響結果。`cmd_bootstrap` 沒有辦法讓子行程略過提示。

---

**三問**

① 原問題的修復效果：
- 正向主張 A：沒圖譜的新 git repo 跑 `install` 會提示 `lumos init`。
  - input：raw git repo、HOME 為拋棄式目錄。
  - expected：stderr 有「還沒接上」與 `lumos init`。
  - case_source：`t_install_hints_init_in_uninit_repo`（案例檔入口，我自行核對過內容）。
  - 修後：`-k t_install_hints` 為 6 passed。
  - 修前：我沒另跑，改以程式差異判斷，`cmd_install` 沒有判目前目錄的程式碼。標「修前證據：未判定（沒跑修前版）」。
- 正向主張 B：`enforcement` 在 half 專案（有圖譜、缺工具檔與 CLAUDE.md）建議 `lumos init --force`，照做會接上。
  - 修後：我獨立跑過，enforcement 印出 `lumos init --force`；`-k t_wire_suggestion` 為 5 passed，含照建議真跑後工具檔裝入。
  - 修前：沒另測，標未判定。
- 正向主張 C：第一次 `init` 說「裝入工具檔 34 支」，不再說 installer 漏。
  - 修後：我實跑 raw repo，輸出「✓ 裝入工具檔 34 支」。
  - 修前（96297778 版）：同一輸入印「結尾自癒:補齊 installer 漏的 34 檔」。
  - 這條同時有修前、修後證據，comparison：由漏檔字樣變成裝入字樣。
  - attribution：有證據的修復效果，但 ef8f2072 之前的 r1 提交已經改過，本輪修補沒有碰這條。
- 正向主張 D：只有三支 `*.gradle.kts` 的專案，`init` 骨架不再猜「Android / Kotlin」。
  - 修前（96297778）：`_推測 看到 3 個 .kts 檔,猜這是 Android / Kotlin 專案`。
  - 修後：`_說明 偵測不到已知的技術棧`。
  - 與 Issue 文字一致。代價是全新 Android 專案在還沒有 .kt 檔時不再得到 `:YOUR_MODULE:testDebugUnitTest` 的 run_cmd 骨架，Issue 已寫明。
- 其他主張（anchor、範本空殼、lint-new 字樣）：
  - 相關測試都 `-k` 跑過全綠：anchor_consumer 5、doctor_stack 4、newsys 13、lint_new_no_config 5、skill 1。
  - `_VENDORED_ALL` 與 `ANCHOR_FILES` 的差集我機械算過，只有 `scripts/test_autonomous_loop.py`，且 vendored 的 hook 都在 `ANCHOR_FILES` 內，交集沒有漏錨點。
  - 沒做變異翻紅，屬未驗範圍。

② 修補處的正常、錯誤、相鄰路徑：
- 正常路徑（已接上的專案不提示）：`wired` 案例有通過。
- 錯誤路徑（非 git 目錄）：install 不提示，與測試一致。
- 非 git 目錄跑 `enforcement` 會建議 `lumos init`。`init` 在非 git 目錄會退回目前目錄、不報錯，所以不算失敗。
- 相鄰路徑：bootstrap 的中間態分支與子行程提示，即 finding 1 與 3。
- 相鄰路徑：`_nodehome_is_skeleton` 的豁免會讓「永遠留空殼、`about_code` 掛很多檔」的新節點在提交與推送都不唸 S15。Issue 與筆記已寫明健檢舊帳段照列，我沒另驗證。

③ 新發現的同一案例修前修後：
- finding 1：同一專案，修前與修後 bootstrap 中間態都印舊句；修後多出第 14 行的新句，兩句衝突，是新暴露、不是新造成。
- finding 2：兩版同文。
- finding 3：修前沒有提示，修後有。

**圖譜鏡頭（固定席逐條）**
- `lumos-cli-lifecycle` 的 `★INVARIANT★`（re-inject 保留 sentinel 外內容）：本輪沒碰 re-inject，`_vendor_toolchain` 的 `_reinject_all` 呼叫順序也沒動，此條不受影響。
- `lumos-cli-read` 的 `★INVARIANT★`（search 預設排除 superseded、不排 stale）：沒碰 search，不受影響。
- `bound-tests-gate`、`guard-kill`、`design-loop`：本輪改動沒碰各自管的程式，不受影響。
- `pitfalls-code-loop`、`loop-convergence-recording`、`reversibility-governance-ledger` 的 `★RISK★`：新增的 `no-config` 提示只改輸出文字，沒改退出碼與帳，沒有風險面變化。
- 其餘「只列名」的節點只改了文字輸出面，沒有牽連。
- 合約對照：Issue 與 Systems 摘要寫的測試名全數存在，我用 `-k` 都跑過；除 t_anchor 外，每支都測到該句說的行為。
- 舊說法漏改：grep「installer 漏」「結尾自癒」只剩歷史計劃與設計文件。`update預覽規範檔變更_計劃.md:66` 仍用「結尾自癒」，屬歷史計劃，不改也不會讓人做錯。
- 筆記寫法：新 WHY 行都帶 `[出處:][因:]`，有 `[不選:]` 與 `[test:]`，沒有新增行號引用。Issue 修法段與 `_project_wire_cmd` 的 docstring 夾「代碼審 r1 抓到」這類過程紀錄，與 CLAUDE.md「過程紀錄不寫進筆記」有出入。同一批既有節點也有這類字樣，只算措辭，不影響行為。

**manifest**
- 我沒另跑 ruff 或 lint-new，表態記錄的 `na` 我沒有推翻的證據。
- 這次改動沒有 async、並行或外呼，與表態記錄一致。

**未驗範圍**
- 沒跑不帶 `-k` 的全套，也沒做變異翻紅。
- Windows 路徑沒驗。
- 修前版本只對 install 提示、gradle 骨架與 vendor 訊息做了直接對照，其餘是讀碼判斷。

臨時目錄已用字面指令刪除，`/tmp/lumos-seat-work/code-新專案接入修補/` 底下只剩其他席位的目錄。

總結:最高等級 major
