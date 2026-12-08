severity: minor

臨時目錄已用字面指令刪除。以下是三問的結果。

## 問 1 分層與放置:對齊
- 修補沒有搬動任何東西。登記時三份檔各填哪一欄,放在 C# 參考檔 `skills/csharp-idioms/security-scans.md` 的相依掃描節。
- 本體 `skills/csharp-idioms/SKILL.md` 的遮罩排查段只加了字。
- 這兩處的分檔方式,跟 kotlin-idioms 本體加參考檔的做法一致。
- 共用手冊 `skills/lumos-project-notes/commands/10-資安護欄.md:103` 只寫「`sarif`,另附覆蓋證明」,沒有 `coverage_path` 這類鍵名。`coverage_path`、`calibration_path` 在 `scripts/lumos` 與 `Systems/安全證據閘` 裡有。
- 所以 C# 參考檔補上鍵名不算第二種登記步驟,不報。

## 問 2 命名與寫法:2 條不對齊

### a1 逐句字樣表的註解標題被新加的項目隔開
severity: minor
blocking: 否
引句:「# 代碼審 r1(通才資安 g1):防「以為掃過、其實沒掃」的兩句後半,刪掉要紅」
file: `scripts/test_lumos.py:147050`
- 修補在這行註解和它底下的兩項之間,插進 `# 代碼審 -std r1(正確性 g3、g4)` 與兩項新字樣。
- 結果是 g1 那兩項(校準樣本沒報出來、CI 結束碼)現在掛在 -std g3、g4 的標題下,標題和內容對不上。
- 同表其他區段都是「標題緊貼自己的項目」。
- 這是修補引入的。

### a2 連結檢查的訊息字串還寫「兩支說明檔」,迴圈已掃四支
severity: minor
blocking: 否
引句:「check("r1fix i2 csharp-idioms 兩支說明檔的 [[連結]] 都指到存在的筆記」
file: `scripts/test_lumos.py:170993`
- 迴圈在 `:170986` 改成 `("SKILL.md", "checks-catalog.md", "security-scans.md", "test-templates.md")`,訊息沒跟著改。
- 紅燈時訊息會講錯範圍。
- 這是修補引入的。

## 問 3 第二種做法:對齊,另有一個 ⚠
- 連結檢查仍然呼叫既有的 `_load_lumos_inproc()._strip_fences_text`(`:170989`),沒有自寫剝圍欄。
- 硬規則整行釘死用 `_csperf_skill_section` 加 `got == [line]`。這是同檔既有的整行相等寫法,不是新的輔助函式。
- 硬規則的整行釘死跟 S30 逐句字樣兩套並存,內容重複,但沒有分岔的風險,不報。

### a3 ⚠ 刪掉這幾句,測試照綠(原本就在,不是修補引入)
severity: minor
blocking: 否
引句:「沒裝 OSV-Scanner、或工具清單沒有相依掃描類的工具時,這一類是**沒掃**,照類別表走人工審查的替代路;不要寫成乾淨。」
file: `skills/csharp-idioms/security-scans.md:212`
- 我把 `w` 這份複本裡的整行刪掉,跑 `python3.14 scripts/test_lumos.py -k csharp_idioms`,結果是 861 passed、0 failed。
- 這句保護的是「沒裝工具不能寫成乾淨」,屬於防「以為掃過其實沒掃」。
- 同一意思的總則在 `:12` 與本體硬規則。`:12` 那句我刪過,會紅。本體硬規則第一條沒有「沒裝」。
- 所以相依掃描這一節沒有獨立的釘子。我判 minor,請編排者決定要不要補一條字樣。

引句:「**錯誤回應是另一條路。** 例外訊息、模型驗證錯誤把輸入原樣回給對方」
file: `skills/csharp-idioms/SKILL.md`(個資〈常見的坑〉)
- 刪掉整行,測試照綠(861 passed、0 failed)。
- 這條防個資外洩。

引句:「**輸出型別漏一層。** 外層用了輸出型別,裡面的巢狀屬性還是實體」
file: `skills/csharp-idioms/SKILL.md`(個資〈常見的坑〉)
- 刪掉整行,測試照綠(861 passed、0 failed)。
- 這條也防個資外洩。
- 兩條都是〈常見的坑〉的建議句,不是硬規則,所以仍標 minor。

## 七條修補有沒有修到(a)
- ① 硬規則整行釘死:三節改壞都會紅。
- ② 遮罩段改成帶鑰匙的雜湊:兩個字樣釘住,刪掉會紅。
- ③ 三份檔各填哪一欄:字樣有釘。
- ④ 指令區塊第一行回 repo 根:字樣有釘。
- ⑤ 連結檢查掃四支:`skills/csharp-idioms/` 資料夾裡正好四支 `.md`,涵蓋完整。
- 我另外對 security-scans.md 與 SKILL.md 做了 20 句刪行實驗,17 句會紅。

不對齊共 3 條,其中 major 0 條。
