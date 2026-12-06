severity: major

## F1 新增告警閘設成 warn 或 off 時,手跑、check、閘三處都不升級
severity: major
blocking: 是
引句:「推送閘接得住的宣告,命中一律不算進分級,對齊與否都一樣」
file: `scripts/lumos:70446`、`scripts/lumos:47591`(`_lint_new_verdict` 讀 `lint_new.gate`)

diff 用 `_lint_gate_covers(cmd)` 判「推送閘接得住」。這個函式只看命令字串裡有沒有 `{LINT_FILES}` 或 `{LINT_FILES_CSV}`。閘會不會擋,還看 `.lumos/config.json` 的 `lint_new.gate`(block、warn、off)和環境變數 `LUMOS_SKIP_LINT_NEW=1`。兩個判準不是同一個。

重現:臨時 repo 的 `.lumos/lint.json` 宣告 `python3.14 every2.py {LINT_SARIF_OUT} {LINT_FILES}`,只改 `app.py` 一行註解,假工具在新增行報一條。範圍是 `HEAD~1..HEAD`。

| 情境 | 舊版手跑 pitfalls | 新版手跑 pitfalls | 新版 check | lint-new rc |
|---|---|---|---|---|
| gate 未設(block) | 未跑 | standard,`lint_not_in_tier=1` | standard,blocked=True(擋) | 1 |
| `{"lint_new":{"gate":"warn"}}` | high | standard,`lint_not_in_tier=1` | standard,blocked=False | 0 |
| `{"lint_new":{"gate":"off"}}` | high | standard,`lint_not_in_tier=1` | standard,blocked=False | 0 |

舊版用 `git show 2263c81cf:scripts/lumos` 取出的複本跑。

gate 設成 warn 或 off 的專案,以前至少手跑會看到 high。這次改動讓它也不升。這正是「本來會升 high,現在兩邊都靜默」的情況。

diff 新寫的提示行也不實。人讀輸出會印「這次新帶進的告警由推送前的新增告警閘另外判」,但 warn 或 off 時閘不判。同一個判準漏的還有 `LUMOS_SKIP_LINT_NEW=1`,我讀碼看到,沒另外實跑。

建議修法:`_push_gate_covers` 改成「有佔位符且閘模式是 block」。

## F2 測試只用 `{LINT_FILES}`,把 CSV 判準改壞測試仍全綠
severity: major
blocking: 是
引句:「cmd = f"{_sys.executable} {helper} {{LINT_SARIF_OUT}} {{LINT_FILES}}"」
file: `scripts/lumos:70411`

這是 `t_tier_lint_only_matches_codeloop_check` 抓不到的改壞。`{LINT_FILES_CSV}` 是 Android detekt 專用的佔位符,diff 的說明和筆記都明講這種宣告也算接得住。

重現:把 `scripts/lumos` 複本第 70411 行改成 `_lint_gate_covers(cmd, kind="list")`。這等於 CSV 宣告的命中又算進分級。

- 複本跑 `python3.14 <複本>/scripts/test_lumos.py -k t_tier_lint_only_matches_codeloop_check`,結果 12 passed, 0 failed,測試照綠。
- 在 CSV 宣告的臨時 repo 上,用改壞的複本手跑 pitfalls,tier 是 high、`lint_not_in_tier=0`;正常版是 standard、`lint_not_in_tier=1`。
- 這個情境下 check 是 standard,所以手跑與 check 又不一致,正是這次要修的錯。
- 把產品碼整個改回舊寫法,測試會紅。但單獨弄壞 CSV 這一條,測試抓不到。

建議補測:宣告帶 `{LINT_FILES_CSV}` 的情境,斷言 `lint_not_in_tier == 1` 且手跑與 check 的 tier 一致。

## F3 `lint_not_in_tier` 在對不齊時把舊債一起算,提示行數字誤導
severity: minor
blocking: 否
引句:「檢查工具報的 {data['lint_not_in_tier']} 條不算進分級(跟推送前的 code-loop check 同一個算法)」
file: `scripts/lumos:70446`

對不齊(工作目錄有未提交的檔)時,`filtered=false` 會全收,所以計數也含舊債。

重現:假工具對 `app.py` 報第 1、2、3 行,改動只動第 2 行。

- 工作目錄乾淨時,`lint_not_in_tier=1`。
- 加一個未追蹤檔後,`lint_not_in_tier=3`。提示行寫「檢查工具報的 3 條」,但新帶進的只有 1 條。

分級本身一致,只有計數誤導。

## F4 議題筆記狀態已 resolved,但〈什麼條件算修好〉仍是未完成的待辦語氣
severity: minor
blocking: 否
引句:「先查清兩者分級輸入差在哪:對同一範圍各跑 `lumos pitfalls --diff <範圍> --json` 與帶 `--no-lint` 的版本」
file: `docs/lumos-toolchain-knowledge/Issues/pitfalls與code-loop-check分級不一致.md`

diff 沒更新這節。讀者會以為根因還沒查。

## 沒有問題的項目(實測結果)

**A.** 以下情境手跑、`--no-lint`、check、lint-new 都一致,沒有新的漏洞:

- `{LINT_FILES}` 與 `{LINT_FILES_CSV}` 兩種宣告,閘預設(block)時都擋(rc1)。
- 命令沒帶 `{LINT_SARIF_OUT}`,或工具沒裝:`ran=[]`,各處都是 standard,lint-new rc3(沒檢查到,不是乾淨)。
- `lint.json` 是壞 JSON:`_lint_load_config` 回 None,各處 standard,lint-new rc0。這是既有行為,不是這次造成。

**A. 只改測試檔、governance 目錄:**

- 舊版手跑判 high,新版手跑判 light,check 是 light,lint-new rc0。
- 閘排除的路徑(測試、`governance/review-reports/` 等)是 `_stack_changed_ok`,和 `_lint_gate_covers` 不是同一個判準。
- diff 承認測試檔這個代價,但沒提到 `governance/review-reports/` 等同類。

**B.** 範圍一致性:check 直接把 `--diff` 範圍交給 pitfalls 子程序,範圍算法沒改。兩個真提交、對齊與不對齊(未追蹤檔)的 tier 都一致。

**C.** vendored 濾除和對齊過濾都在 `_lint_not_in_tier` 計算之前,所以計數不含它們。`--no-lint` 或沒有宣告時,JSON 沒有 `lint_not_in_tier`,但改動前就缺 `lint_ran`、`lint_skipped`,而且測試用 `.get`,不影響讀取端。

**固定席筆記:**

- 我沒有逐篇比對固定席節點的內容。
- diff 沒有動 `_codeloop_pitfalls_tier` 與 d7(`--no-lint` 快算),所以我判這份改動不破壞 d7 的裁定,也不影響綁定測試閘等其他固定席的合約。
- 筆記說「新帶進的告警本來就由新增告警閘另外擋」,只在 gate=block 時成立。這是 F1 的文件面。

**角色卡、棧別效能表態:** 本案是同步 CLI,沒有 async、HTTP、DB 或長活快取,表態記錄的「不適用」說法成立。

## 收尾

- 已照字面跑 `rm -rf /tmp/lumos-seat-work/code-手跑分級跟推送閘一致/正確性-sonnet`。
- git 只有兩類操作:
  - 在臨時目錄裡的臨時 repo 內 init 與 commit。
  - 對 `/Users/enzo/harness/lumos-tier-sync` 只做唯讀的 `git show 2263c81cf:scripts/lumos`。
- 沒有在任何既有工作樹跑 commit、reset、restore、checkout、switch、stash 或 branch,也沒有改 lumos-tier-sync 裡的檔案。
- 變異測試用的是臨時目錄裡的複本。

總結:最高等級 major,共 4 條 finding(2 major、2 minor)
