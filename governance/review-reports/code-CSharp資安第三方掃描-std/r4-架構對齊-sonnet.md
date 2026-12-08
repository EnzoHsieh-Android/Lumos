severity: minor

我只審這一輪的修補。三問裡有一處措辭內部不一致(a1),其餘都對齊。我另外把區塊原文貼進臨時 repo 實跑過。

## 1. 分層與放置:對齊
- 區塊與說明都還在 `skills/csharp-idioms/security-scans.md`〈相依套件弱點掃描當資安證據〉。本體 `skills/csharp-idioms/SKILL.md:222` 只留規則與指路,沒有把長做法寫回本體。
- 本體三節的硬規則沒動,仍由 `_CSSECDOC_HARD_RULES`(`scripts/test_lumos.py:147763`)整行釘住。
- 這輪沒有把共用手冊的內容寫進單一棧的技能檔,也沒有反過來。

## 2. 命名與寫法:對齊,有一處措辭不一致
- 新常數 `_CSSECDOC_OSV_BLOCK`(`scripts/test_lumos.py:146999`)沿用 `_CSSECDOC_*` 命名,行尾註解的寫法也跟 `_CSSECDOC_SECRET_NEG` 一樣。
- 「整行相等才算過」的做法在 `_CSSECDOC_HARD_RULES` 已有先例。
- 測試只用既有輔助函式 `_csperf_fences` 和 `_csperf_skill_section`,沒有自寫讀檔或切節。
- 同一個 bash 區塊:`security-scans.md` 裡原本只有它在 `rm -f` 後用 `exit 2` 收尾,現在文件和測試都有明講這個結束碼,說法對得上。

## 3. 第二種做法:沒有引入
- 登記證據的步驟和欄位名沒有另立,說明仍指向 `commands/10-資安護欄.md`。
- 整段釘死跟 S1 的逐道釘不同,但屬於同一檔已有的整行釘法,不算新做法。

我也驗了你點名的行為面,都沒有問題:
- **實跑方式**:臨時 repo 有 `Api/`、`Worker/`、`工作/` 三個鎖檔,`dotnet` 和 `osv-scanner` 用假指令。我是從 `Api/` 底下用 `/bin/bash`(macOS 3.2)和 `zsh` 各跑一次。
- **`read -r -d ''`**:bash 3.2 認得,三個鎖檔(含中文資料夾)都列得出來。
- **結束碼 1(有弱點)**:兩份報告留在 repo 根,整段回 0。
- **結束碼 0**:整段回 0,報告也都在。
- **結束碼 127(兩道都失敗)**:兩份報告被刪,印「沒掃完」,整段回 2。
- **只有一道失敗**:我沒另外跑。看程式,`rc1` 或 `rc2` 任一大於 1 就會走刪報告、回 2 的分支。
- **鎖檔過期、dash、Linux**:這次沒跑。
- **測試漏洞(c)**:區塊被整個搬走時,第一個含 `osv-scanner scan source` 的 bash 區塊對不上釘值,測試紅。多出第二個含 osv-scanner 的區塊時,`len(cmds)==2` 那條會紅。沒有看到能讓測試照綠的改壞。

## a1:計劃〈要人裁〉第 18 條標題與內容的數量對不上
severity: minor
blocking: 否
引句:「代碼審時相依掃描那個指令區塊也改成同一種整段貼上的形狀,而且連三輪各被打出新洞」
file: `docs/lumos-toolchain-knowledge/Projects/CSharp資安第三方掃描_計劃.md`(`r4-repair.patch` 的 @@ -470 那一處,標題 `**兩個對照區塊要不要做成工具指令。**`)
具體失敗場景:標題和前半句仍寫「兩個對照區塊」、「只在 macOS 的 bash、zsh、dash 跑過」。新接的句子卻說「三個區塊是同一題」。相依掃描區塊其實只在 bash 和 zsh 實跑過,沒跑 dash。下一個讀者算不出到底是兩個還是三個,也不知道 dash 驗過哪幾個。
修法:把標題和前半句改成三個區塊,並寫明相依掃描那個只跑過 bash 和 zsh。

不對齊共 1 條,其中 major 0 條。
