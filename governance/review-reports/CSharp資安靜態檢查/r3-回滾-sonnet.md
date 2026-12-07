severity: major

整體判斷:〈回退〉大方向走得通,實跑沒發現會拆掉主線既有東西的步驟。但清單有一處字面照做會刪到地基既有的測試,另有幾處漏列。我已刪除自己的臨時目錄。

**實跑結果(沒有 finding)**
- 在主線複本套上 r2 規則包補丁加範圍 7 原型,跑六種入口:Kotlin 整套、`--json`、`--catalog-only`、C# `--choice-pack`(含 `--json`)、`--alert-pack`。前五種的輸出與離開碼跟主線版逐字相同(去掉路徑差異後比對),只有 `--alert-pack` 的條數從 4 條變 15 條。
- `t_kotlin_rulepack_check_unchanged_by_alert_pack` 沒被 `-k csharp` 涵蓋,我沒跑這支測試本身。它對真規則包跑 `--alert-pack --json --fp-must-hit --require-ignores` 的路徑,我用同樣參數在複本上跑過,結果通過。
- CI 釘的是 ast-grep 0.51.1(`.github/workflows/ci.yml:106`),計劃只寫「只在 0.51.2 實跑過」。我另裝 0.51.1 實跑,`--inspect entity` 可用,自檢通過。
- 規則代號沒有撞號:1 到 25 在「現有 + 第一批 + 保留常數 + SGC-4」裡全部有主,下一個空號是 SGC-26。
- 「已接地基的消費專案」只宣告 `sgconfig.yml` 時,11 條規則進來和日後升到接閘級都不會被擋到既有存量。依據是 `_lint_new_key`(`scripts/lumos:48194`)用規則、檔、片段當身分,而且兩版用同一份設定掃,只擋新增。

**Finding 1**
severity: major
- 位置:〈回退〉「規則包(範圍 2,逐檔)」。
- 問題:字面寫「拿掉本計劃的規則包測試(S1–S7 的)」。S6 綁的 `t_csharp_rulepack_samples` 是地基既有的分級釘測試,不是這份計劃新增的;上一句只說「期望減回去」。
- 具體步驟與後果:逐條對著 S1 到 S7 拿掉測試的人,會把 S6 的那支一起刪掉。主線版在 `scripts/test_lumos.py:142467`。
- 修法:改成「拿掉 S1–S5、S7 的新測試;S6 綁的既有測試只減回期望,不刪」。
- blocking: 是。不改,照字面做會刪到地基既有測試。
引句:「拿掉本計劃的規則包測試(S1–S7 的)」

**Finding 2**
severity: minor
- 位置:〈回退〉「範圍 7」。
- 問題:原型差異(`evidence/r2fold/範圍7原型_r2_check.py.diff.txt`)在 `check.py` 加了 `import stat`,只有新版 `_alert_read` 用它。回退清單只說把 `_alert_read` 改回主線寫法,沒說要拿掉這個 import。
- 實跑:在主線 `check.py` 加上 `import stat` 後跑 `ruff check --select F401`,回 `F401 stat imported but unused`。專案的推送前掛鉤跑 ruff,會擋下回退提交。
- blocking: 否。擋下後實作者看得到訊息,補一行即可。
引句:「`_alert_read` 改回主線原本的寫法(先看是不是檔,只分「不在」與「不是 UTF-8」)」

**Finding 3**
severity: minor
- 位置:〈回退〉「圖譜」一條與「規則包(範圍 2)」的技能文件那句。
- 問題:落地時才加、不在補丁裡的東西沒進回退清單,共三處。
  - 範圍 6 要求改的 `Projects/CSharp後端平移總路線_計劃` 第 4 層進度列,圖譜回退沒提;退版後它仍寫資安檢查已落地。
  - 範圍 2 說「落地時另加一句」超大檔那句,補進〈回合結束檢查〉,回退只列兩處技能文件改動,沒列這句。
  - 計劃自己的 REVISIT(2027-01-31、03-05、06-05)沒人收;06-05 那條叫人「照〈回退〉逐條刪掉」已不存在的規則,退版後 doctor 到期仍會唸。
- 後果:下一個讀圖譜的工作階段會被進度列誤導,doctor 會唸過期提醒。
- blocking: 否。
引句:「用 `lumos remove` 撤掉本計劃加進 `Systems/csharp規則包` 的 `about_code` 項」

**Finding 4**
severity: minor
- 位置:〈回退〉「範圍 7」最後一句,只撤「跟掃描工具對」這一道。
- 問題:步驟只列刪兩支函式、一行呼叫、拿掉 S23 的測試。範圍 6 的圖譜行也要撤:`Systems/kotlin規則包` 有一行 PITFALL 的 `[test:]` 綁 `t_csharp_rulepack_loaded_rules_match`,另有一行 WHY 描述這個機制。
- 後果:局部撤除後這兩行的測試綁定變成懸空(測試已刪),推送前的測試綁定存在檢查會擋下。WHY 也還在講已不存在的機制。
- blocking: 否。
引句:「只想撤「跟掃描工具對」這一道時」

**Finding 5**
severity: minor
- 位置:〈回退〉「只撤一條規則」第 5 步。
- 問題:測試期望清單沒有 `t_csharp_rulepack_security_toplevel_order`(S3),它寫死 SGC-17 的命中行為。要撤的是 SGC-17 時,刪掉規則檔後它必紅。清單也沒提 S2 裡 SGC-10 專屬的 `FrameworkRejectsAnyOrigin.cs` 不被命中那條斷言。
- 後果:實作者要靠第 8 步跑 `-k csharp` 才看到紅,與「靠測試」的說法一致,但清單不完整,每條規則的清單要靠試錯補。
- blocking: 否。
引句:「測試期望:`_CSPACK_LEVELS` 拿掉那一條;`t_csharp_rulepack_samples` 比的條數字樣」

**Finding 6**
severity: minor
- 位置:範圍 9 的整句釘與負向斷言(S21、S22),加上附錄 G 的升級同步清單。
- 問題:S22 只要求「測試應紅」,沒要求訊息指出該改常數或哪一句。〈回退〉自己承認「訊息只會說節首段缺那一句、不會說該動測試」。S21 的否定詞是固定五個詞,碰到 `sgconfig-review.yml` 的句子換說法就紅。附錄 G 的「升級要同步改」清單沒列這兩支測試。
- 後果:日後正當改寫文件(例如規則升到覆核級後要講怎麼宣告 `sgconfig-review.yml`),會被這兩支擋下,而且訊息指不到該改測試哪裡。目前只有 SGC-11 是 info,且附錄 G 第 4 道說它沒有升級路徑,所以這條路徑暫時是名義上的。
- blocking: 否。
引句:「訊息只會說節首段缺那一句、不會說該動測試」

**Finding 7**
severity: minor
- 位置:範圍 5 與〈回退〉「配方(範圍 1)與手冊段(範圍 5)」。
- 問題:範圍 5 寫「另在三張既有的表各加一句指過去」,實際是〈五〉判斷表一列加〈六〉修法表兩列,共三列、兩張表。〈回退〉寫的是一列加兩列,兩邊不一致。
- 後果:照「三張表」找的人會去找不存在的第三張表。
- blocking: 否。
引句:「另在三張既有的表各加一句指過去」

**Finding 8**
severity: minor
- 位置:〈回退〉「消費專案」與範圍開頭「上線前查消費專案」那一道 grep。
- 問題:文字寫「沒有的結束碼 1」,但消費專案沒有 `.lumos/lint.json` 時 grep 回 2 並印警告。我用不存在的路徑實跑,結果是 rc=2。
- 後果:用結束碼分「有宣告」「沒宣告」的腳本會把沒有宣告檔的專案當成出錯。
- blocking: 否。
引句:「有宣告的印出那一行,沒有的結束碼 1」

總結:最嚴重是 major,blocking 共 1 條(Finding 1),其餘 7 條是 minor、不擋。
