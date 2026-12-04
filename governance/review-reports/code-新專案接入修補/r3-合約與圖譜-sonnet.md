severity: minor

1. 開場掛鉤的提醒說「還沒接上的專案是 lumos init」,但判準對有圖譜的專案給的是 `lumos init --force`。
severity: minor
blocking: 否
引句:「細節與修法:在專案根跑 lumos enforcement,它會照專案狀態說該跑哪一句(還沒接上的專案是 lumos init)」
file: `scripts/hooks/claude/lumos-entry-hook.py:191`
失敗場景:只用 `init --no-hooks` 建了圖譜的專案,兩道 git 掛鉤都 inactive。
- 開場提醒的括號寫 `lumos init`。
- 同一專案跑 `lumos enforcement`,實測印的是 `lumos init --force`。
- 照括號字面跑 `lumos init`,依本次 diff 自己的說法只會刷紀律區塊,原地打轉。
- 提醒前半句有叫人先看 enforcement,所以不會必然做錯。
- 但括號是這次新增的,和 `_project_wire_cmd` 的判準、Issue 與筆記的說法不一致。
- 測試 `t_entry_hook_enforcement_alert` 只檢查「有 lumos init、沒有 install --force」,抓不到這個。
歸因:有證據的修復回歸(文件層)。修前版 `2f7378c` 的該行是「多半是在專案根跑 lumos install --force」,修後版 `d7e0226` 才出現這個括號(`git diff 2f7378c d7e0226` 為證)。

2. `cmd_bootstrap` 的 docstring 仍寫中間態「提示跑 init 補齊」,實際已改為依 `_project_wire_cmd` 教 `lumos init --force`。
severity: minor
blocking: 否
引句:「vendored(中間態)→提示跑 init 補齊｜無 vault→_confirm_tty 確認(y 才 auto-init;--init 免確認)｜」
file: `scripts/lumos:39252`
失敗場景:接手的人讀 docstring,以為中間態教的是不帶 `--force` 的 `lumos init`。
- 實測中間態印的是 `lumos init --force`。
- 這是本席主題 ③ 要找的漏改的舊說法之一。
歸因:有證據的原有漏查。修前版 `2f7378c` 的 `scripts/lumos:39245` 同一句,內容完全相同,沒被這次修補更動。

3. Systems 筆記和 Issue 對「第一次裝」的判法有兩種講法,和程式不一致。
severity: minor
blocking: 否
引句:「vendor 結尾那圈逐檔複製是唯一的工具檔複製步驟,訊息分三種:專案裡一支工具檔都沒有時說「裝入工具檔 N 支」」
file: `docs/lumos-toolchain-knowledge/Systems/lumos-cli-lifecycle.md:50`
失敗場景:
- 程式的判法是 `fresh = not (root / "scripts" / "lumos").exists()`,只看 `scripts/lumos`。
- 專案自己有一支同路徑檔(例如 `scripts/hooks/claude/check-graph-sync.py`)但沒有 `scripts/lumos`,程式仍印「裝入工具檔」。測試 `t_vendor_message_first_init_vs_refill` 就是這個情境。這和「一支工具檔都沒有」的字面不符。
- `Issues/init印installer漏檔讓人以為安裝出錯.md` 的〈修法〉同一段先說「先看專案裡有沒有任何一支工具檔」,下一句才改說看 `scripts/lumos`,同一段前後矛盾。
歸因:未判定。修前版的這兩段文字也有同樣的句子(`git show 2f7378c:` 各 grep 到 1 筆),但程式碼的 `scripts/lumos` 判法是否在 2f7378c 之後才改,我沒有追到。

三問
1. 原問題的修復效果有何行為證據?
   - 六個毛病各自跑了關鍵字測試,全綠。通過數:
     - `wire_` 29
     - `enforcement_sugg` 14
     - `install_hints` 6
     - `vendor_message` 10
     - `bootstrap_autoinit` 13
     - `entry_hook_enforcement` 13
     - `gradle` 4
     - `no_config` 8
     - `anchor_consumer` 5
     - `newsys` 15
   - 我另造專案實跑:
     - 只有圖譜的 repo 跑 `install`,stderr 印提示加 `lumos init --force`。
     - 同一個 repo 跑 `enforcement`,建議 `lumos init --force`。
     - 圖譜、`scripts/lumos`、CLAUDE.md 都齊的 repo 跑 `install`,不提示。
     - 目錄名含換行的 repo,路徑被跳脫成 `\u000a`,提示仍是兩行。
   - 測試不是只會通過。我逐道拿掉守衛重跑,測試都翻紅:
     - `enforcement` 的 `and` 改成 `or`:3 條紅。
     - 拿掉 CLAUDE.md 檢查:2 條紅。
     - 「第一次裝」改成只看任一工具檔:2 條紅。
     - 拿掉 bootstrap 的 `cwd=home`:1 條紅。
     - 拿掉獨立圖譜(`vault == root`)判斷:2 條紅。
     - 空殼判斷永遠為否,以及忽略正文:各 1 條紅。
     - 錨點清單改回整份 `ANCHOR_FILES`:1 條紅。
     - 拿掉 `*.gradle.kts` 排除:1 條紅。

2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?
   - 已驗成立:
     - 非 git 目錄與已刪掉的目前目錄,`install` 都回 0。
     - 獨立圖譜 repo 不提示。
     - 新 Issue 描述的「專案層齊了、只缺 `core.hooksPath`」仍建議 `install --force`。我在修前版 `2f7378c` 與修後版 `d7e0226` 各跑一次,輸出相同,所以是原有行為,Issue 也自承。
     - 5 支新增測試名與 `[test:]` 欄位的名稱在 `scripts/test_lumos.py` 都存在。
     - 新 Issue 與 6 篇被改的筆記 `lumos lint` 都是 0 問題。
   - 殘留:bootstrap 的 `vendored` 判準(看 `scripts/merge-claude-settings.py`)和 `_project_wire_cmd` 的判準(看 `scripts/lumos` 與 CLAUDE.md)不同。bootstrap 中間態有 `|| "lumos init --force"` 兜底,我找不到會做錯的輸入,所以不算 finding。

3. 新發現的同一案例,修前、修後各是什麼結果?
   - finding 1:修前版沒有這個括號;修後版有,並與判準不一致。
   - finding 2:修前版與修後版都是同一句舊說法。
   - finding 3:兩版文字相同。

未驗範圍
- 一般專案的 `lumos bootstrap`、`lumos update` 真跑,以及「新 clone 後跑 bootstrap/update 能把 `core.hooksPath` 接上」這句繞法。我只讀了程式,沒實跑。
- 全套測試(照規定沒跑)。
- slim 版專案的行為。

總結:最高等級 minor
