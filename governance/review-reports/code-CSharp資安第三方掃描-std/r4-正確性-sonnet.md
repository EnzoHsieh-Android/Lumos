severity: minor

我在臨時 repo 把 security-scans.md 的相依掃描區塊原文實跑了一遍。repo 是 `Api/`、`Worker/` 兩個開了鎖檔的專案,從 `Api/` 底下用 `/bin/bash`(macOS 3.2)、brew 的 bash 5.3 和 zsh 各跑一次,工具是 dotnet 9 與 osv-scanner。沒有發現會讓人以為掃過、其實沒掃的問題,只有兩條 minor。

**實跑結果(作者沒跑的情境)**
- **有弱點(兩道都回 1):** 三種 shell 都一樣。`deps.sarif` 與 `deps.json` 落在 repo 根,還原迴圈跑完,整段結束碼 0。報告有留下。
- **osv-scanner 不在 PATH:** 兩道都印 127,印出「沒掃完」,兩份報告刪掉,整段結束碼 2。
- **鎖檔過期(改了專案檔版本、沒更新鎖檔):** 還原失敗,整段結束碼 1,兩道掃描都沒跑。一開始的 `rm -f` 已先刪掉舊報告,所以不會留舊檔。
- **只有一道失敗(JSON 那份被一個叫 `deps.json` 的資料夾擋住):** `rm -f` 對資料夾失敗,`set -e` 讓整段在掃描前就停了,沒留下半套報告。
- **`read -r -d ''`:** macOS 內建 bash 3.2 認得,三種 shell 的列舉與還原都正常。

**文件對得上嗎**
- **區塊下方說明:** 說明的「第三行」就是 `root=…` 那行,「結束碼三種意思」也都跟實測一致。
- **SKILL.md 硬規則:** 「結束碼不是 0 或 1 算沒掃」跟區塊行為一致。
- **整段釘死的測試:** `bl == list(_CSSECDOC_OSV_BLOCK)` 是逐行相等,區塊少一行或改一字都會紅。

**g1:`rm -f` 會連使用者自己放在 repo 根、剛好同名的檔一起刪**
severity: minor
blocking: 否
引句:「rm -f deps.sarif deps.json」
file: `/Users/enzo/harness/lumos-csharp-sec-tools/skills/csharp-idioms/security-scans.md:157`
- 場景:repo 根本來有一支使用者自己的 `deps.json`(實驗時我也確實放了一支)。照貼區塊,一開始就被 `rm -f` 刪掉。就算整段沒跑到掃描,檔也沒了,報告檔名也沒有提醒先換名。
- 這是新修補引入的:上一版沒有這行 `rm -f`。
- 為什麼只算輕微:報告名稱固定、同名檔很少見,而且舊版掃描本來就會覆寫它。差別只是失敗時也消失。
- 只需在說明補一句「這兩個檔名會被覆寫與刪除」。

**g2:整段釘死的測試只釘第一個含 osv-scanner 的 bash 區塊**
severity: minor
blocking: 否
引句:「blk = next((b for b in _csperf_fences(sec, "bash") if "osv-scanner scan source" in b), "")」
file: `/Users/enzo/harness/lumos-csharp-sec-tools/scripts/test_lumos.py:147107`
- 場景:若同節後面加了第二個 bash 區塊,內含縮排過的 `  osv-scanner scan source …`,它不會被 `ln.startswith("osv-scanner")` 計入 `cmds`,也不會被整段比對檢查。這樣第二個區塊的防呆可以全被拿掉,測試照綠。
- 為什麼只算輕微:要刻意縮排才會漏,而且這一輪的修補沒有引入這個洞,是原本就在的。
- 若要補,加一條斷言:整節含 `osv-scanner scan source` 的 bash 區塊恰好一個。

**圖譜固定席**
這份 diff 只動文件、測試與筆記,沒碰 `scripts/test_lumos.py` 以外的工具程式。
- **測試假綠形態(★INVARIANT★ 還原翻紅釘):** 新測試是以文字比對守住區塊,不是修 bug 的還原釘,不牴觸。
- **授權與歸屬(★INVARIANT★ 不得把授權檔放進白名單、檔頭要有 SPDX):** 沒有變動白名單或工具檔頭。
- **lumos-cli-read、design-loop、測試執行器等其餘節點:** 沒有行為變動。

**我讀過的檔**
- 派工詞檔(`/private/tmp/claude-501/s/775841488459/scratchpad/secAstd-r4-prompt-正確性-sonnet.txt`)
- `r4-repair.patch`
- `r4-pkgA-skills.patch` 的 osv-scanner 相關段落(只讀到那幾段)
- `skills/csharp-idioms/security-scans.md`:相依掃描整節
- `skills/csharp-idioms/SKILL.md`:硬規則段落
- `scripts/test_lumos.py`:`_CSSECDOC_OSV_BLOCK` 與 `t_csharp_idioms_dependency_scan_evidence`

臨時目錄 `/tmp/lumos-seat-work/code-CSharp資安第三方掃描-std/正確性-sonnet` 已刪。
