severity: minor

1. 開場掛鉤提醒與 install 提示的缺項說明,只寫「缺工具檔」,沒提缺 CLAUDE.md。
severity: minor
blocking: 否
引句:「有圖譜但缺工具檔的是 lumos init --force」
file: `scripts/hooks/claude/lumos-entry-hook.py:184`(行號依 diff 估計,我沒有逐行核對修後檔案)
失敗場景:`_project_wire_cmd` 在缺 CLAUDE.md 時也給 `lumos init --force`,測試 `t_enforcement_suggestion_follows_each_condition` 也釘了這點。開場掛鉤的句子和 lifecycle 新 WHY 前半段「沒圖譜或沒 vendored scripts/lumos」只列工具檔。三個月後的讀者看到「工具檔都在」,就不會想到缺 CLAUDE.md 也算沒接上。後半段有補,所以只是措辭不全。
歸因:有證據的修復回歸。這句是 d7e02266 到 9be80f40 之間新寫的。查證:`git -C <clone> diff d7e02266d..9be80f404 -- scripts/hooks/claude/lumos-entry-hook.py`。

2. lifecycle 的 bootstrap 四分流 KEY 行,和同一篇新寫的 WHY 判準互相矛盾。
severity: minor
blocking: 否
引句:「中間態(有vault無vendored,_vault_in 只看名稱防假陽性疊動作)→提示補齊不自動動」
file: `docs/lumos-toolchain-knowledge/Systems/lumos-cli-lifecycle.md:22`
失敗場景:本輪 bootstrap 的「已接上」判準,從 `merge-claude-settings.py` 存在改成 `scripts/lumos` 與 CLAUDE.md 都在。中間態的提示也從 `lumos init` 改成 `lumos init --force`。KEY 行和 `Projects/bootstrap一鍵對稱_計劃.md` 第 16 行與第 44 行仍是舊說法,第 44 行寫的是「跑 `lumos init` 補齊工具」。依計劃表去做,在只建圖譜的專案上跑不帶 --force 的 init,只會刷紀律區塊,原地打轉。
歸因:有證據的修復回歸(舊說法漏改)。查證:`grep -rn "merge-claude-settings\|中間態" docs/lumos-toolchain-knowledge/Projects/bootstrap一鍵對稱_計劃.md`。同一份計劃本來就在講中間態,所以也可算原有漏改。

3. bootstrap「已接上」的判準,比修補前鬆了一截。
severity: minor
blocking: 否
引句:「if vault is not None and wire_cmd is None and vault != root:」
file: `scripts/lumos`(cmd_bootstrap,約 39290 行;行號依 diff 估計)
失敗場景:專案有圖譜、`scripts/lumos`、CLAUDE.md,但缺 `merge-claude-settings.py`。這種專案修補前被判成中間態,提示 `init --force`;修補後被判成已接上,直接設 `core.hooksPath` 並印「✓ hooks:core.hooksPath 已設」。我在抛棄式家目錄實測:刪掉 `scripts/hooks` 與 `merge-claude-settings.py` 後跑 bootstrap,修補後印「✓ hooks 已設」並回 rc0,隨後 `lumos enforcement` 顯示 pre-commit、pre-push 仍是 inactive(「pre-commit 缺」),且建議 `lumos install --force`,照做仍接不上。修補前的 d7e02266 在同一現場印 `⚠ …無 vendored 工具——跑 lumos init --force 補齊`。另測只刪 `scripts/hooks`、保留 `merge-claude-settings.py`:修補前後行為相同,都印「✓ hooks 已設」。所以這是新判準放過的窄案例,不是整類新洞。
歸因:有證據的修復回歸,限於缺 `merge-claude-settings.py` 的現場;「掛鉤目錄缺但 hooksPath 已設」本身是原有漏查。

## 三問

① 原問題的修復效果:下列都在同一案例上跑過,修前與修後各有結果。
- 缺 `scripts/hooks` 的專案,install 與 enforcement 都叫 `install --force`,照做仍接不上。新 Issue 的繞法成立:在 `core.hooksPath` 被 unset 的專案跑 `install --force` 後,pre-commit 與 pre-push 仍是 inactive;再跑 `lumos bootstrap` 才變 active。
- 只有 Gradle 建置腳本的專案:基準版 96297778 的 init 骨架印「猜這是 Android / Kotlin」,修後印「偵測不到已知的技術棧」。Issue 的連帶行為說明屬實。
- 沒宣告檢查工具:`lint-new --diff` 修前只印一行刻意不查,修後多印「退出碼 0 在這裡是刻意不查…」,兩版 rc 都是 0。
- 狀態變異驗證:拿掉「只豁免新節點」的條件,`t_newsys_skeleton_exemption_only_new_and_empty` 翻紅。拿掉「摘要空」的條件,同一支翻紅。拿掉「正文只有標題」的條件,這一支不翻紅,但 `t_newsys_code_not_hinted_unmentioned_at_commit` 翻紅。把 `fresh` 固定成 True,`t_vendor_message_first_init_vs_refill` 翻紅。Issue 說「豁免的兩個條件各自由 `t_newsys_skeleton_exemption_only_new_and_empty` 守」,正文那一半其實是另一支守的,這句不精確,但行為有守住。

② 修補處的正常、錯誤與相鄰呼叫路徑:
- 相鄰路徑:install 的 stderr 提示、獨立圖譜 repo、怪名目錄、目前目錄被刪、bootstrap 相對路徑與 `.resolve()`,相關測試都綠。測試是 `t_wire_cmd_edges_standalone_vault_and_odd_paths`、`t_bootstrap_relative_home_wired_judgment_and_odd_names`、`t_enforcement_suggestion_follows_each_condition`、`t_entry_hook_enforcement_alert`、`t_bootstrap_autoinit`、`t_update_dry_run_lists_vendored_changes`。
- 錨點清單:`ANCHOR_FILES` 裡不在 `_VENDORED_ALL` 的只有 `scripts/test_autonomous_loop.py`,消費專案沒有漏掉其他守衛檔。
- 例外是 finding 3 那個窄案例。

③ 新發現的同一案例,修前與修後:
- finding 3:修前是中間態提示,修後是「✓ hooks 已設」。
- finding 1、finding 2 是文字,新說法只在修後。

## 圖譜鏡頭

固定席逐條判:
- lifecycle 的 INVARIANT(re-inject 只覆蓋 sentinel 之間 body)沒被碰到,綁定測試 `t_reinject_preserves_outside` 存在。
- 其餘席(codex-harness、cli-read、pitfalls-code-loop、測試假綠形態、bound-tests-gate、guard-kill、design-loop)只是牽連檔重疊,沒有改到它們的合約句。
- 備援段不必答。

筆記寫法:
- 新 Issue 與其他 8 篇改過的節點,`lumos lint` 全部 0 問題。
- 新 Issue 摘要有 `[出處:]`、`[根因:]`、`[repro:]`。
- 新 Issue 內文有「那次修補沒有改它」這類過程敘述,屬措辭,不是違規。

測試名:文件裡列的 16 支測試方法在 `scripts/test_lumos.py` 都真的存在。我實跑過其中 9 支以上,全綠。

舊字樣掃描:
- README、skills 的 SKILL.md、skills 的 commands/*.md、`docs/指令參考.md` 與 `ONBOARDING.md`,沒有「補齊 installer 漏的」「結尾自癒檢查」這類舊字樣。
- `commands/07-安裝維運.md` 第 7 行沒提 install 結尾多了 init 提示,屬缺漏,不是錯誤。
- `Projects/Android寫法寫完當下自動檢查_計劃.md` 第 42 行仍寫「rc0 才派」,沒補 no-config。它是計劃歷史,Issue 已用連結承接。

pitfalls manifest:我沒有另跑 ruff 或 `lint-new`。唯一相關的是在抛棄式專案跑 `lint-new --diff`,結果見三問 ①。

## 已驗與未驗範圍

已驗:以上實測與變異都在 `git clone --shared` 的複本上做,並用拋棄式 HOME。已刪我自己那一層臨時目錄。

未驗:
- Windows 路徑與 `_kill_esc` 的實際終端效果。
- 全套測試(對話裡不跑)。
- enforcement 在 `docs/` 讀不了時的行為。案例檔已標它沒改,修補前就會 traceback。
- gradle-only 的 Android 新專案現在拿不到 Android 骨架推測,這是已揭露的取捨,不是缺陷。

總結:最高等級 minor。
