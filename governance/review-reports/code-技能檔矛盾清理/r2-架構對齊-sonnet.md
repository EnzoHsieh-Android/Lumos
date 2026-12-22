severity: major

## F1 設計審參考檔的記帳段,跟入口頁對輕量審是兩套記法
severity: major
blocking: 是
引句:「light 檔不帶 `--round`;同輪另由一筆彙總帶處置清單,寫法見 `SKILL.md` 第 7 步」
file: `skills/lumos-design-loop/reference.md:129`

⚠ 交編排者:這句可以讀成「後半句只講非輕量審」,但字面接在「light 檔不帶 `--round`」後面,讀的人會以為輕量審也要另記一筆帶處置清單的彙總。入口頁寫的相反:輕量審「不記處置帳」、不帶三個 set,帶了會被擋。同一段下面的指令範本還固定寫著 `--round rN`。接手的人得在兩份之間猜。建議把輕量與非輕量分成兩句,輕量直接指向入口頁那條。

依據: file: `skills/lumos-design-loop/SKILL.md:56`

## F2 新測試放行歷史句的辦法,跟鄰居測試不同
severity: minor
blocking: 否
引句:「or ("--gate --panel" in ln and "舊" not in ln and "回放" not in ln)]」
file: `scripts/test_lumos.py:81280`

同樣是守「停用寫法不得出現在現行檔」,鄰居 `t_templates_no_stopped_canary_phrases` 的 `live_lines` 放行帶 `~~`、`⛔`、「作廢」、「停用」的行。新測試改認「舊」「回放」,而且只套在 `--gate --panel`;其他停用指令完全不放行。照鄰居慣例寫一行「⛔ 停用:植 bug canary」,這支新測試會紅。守的範圍不同,結構沒問題,只是兩套放行規則要分開記。

依據: file: `scripts/test_lumos.py:81294`

## F3 兩支迴圈手冊引用步驟的方式分岔
severity: minor
blocking: 否
引句:「完整順序與編號以 SKILL.md〈一輪怎麼跑〉為準,引用時寫節名、不寫號碼」
file: `skills/lumos-code-loop/reference.md:26`

代碼審參考檔拿掉節號、改用節名。同層的設計審參考檔仍用 2.5、4 ③、7 這些號碼,並寫明「其餘編號照舊」;這次 F1 那句也是用「第 7 步」指路。代碼審參考檔本身也還有「第 6 步」這類指向入口頁的寫法。

依據: file: `skills/lumos-design-loop/reference.md:98`

## F4 代碼審歷史檔的搬入段標題,跟同檔另一段格式不同
severity: minor
blocking: 否
引句:「## 舊多席制(panel)與收斂判準(處置閘上線前;2026-12-23 搬入)」
file: `skills/lumos-code-loop/history.md:78`

同檔第 35 行與設計審歷史檔都用「搬入(2026-12-23):內容」開頭,這一段改成主題在前、日期放括號裡。目錄第 2 項也因此改成「接著是…」併在前一項裡。

依據: file: `skills/lumos-code-loop/history.md:35`

## 三問

**1. 分層與依賴方向:大致一致。** 停用流程放各技能的 `history.md`、參考檔與範本指路、入口頁指到附檔,跟既有編排相同(`skills/lumos-code-loop/SKILL.md:118-121`)。新問題單放在 `Issues/`,由手冊用雙中括號指過去,也是既有做法。唯一的缺口是 F1,同一條記帳規則在入口頁與參考檔各寫一份,內容對不上。

**2. 命名與錯誤處理:大致一致。**
- 新測試用 `_need_src`、「★前置★」斷言與 `[計劃名 S1]` 文件字串,跟鄰居相同(`scripts/test_lumos.py:146`、`:81284`)。
- 問題單的四段標題與開頭欄位,跟 `Issues/` 多數單一致(例如 `Issues/輕量設計審紀錄只在本機帳乾淨clone推送誤擋.md`)。
- 兩行 `WHY:` 的欄位寫法跟 `Systems/pitfalls-code-loop.md` 既有行一致。
- 偏差是 F3、F4。

**3. 第二種做法:沒有引入新的架構做法,也沒有重寫既有輔助函式。** 新測試裡的 `norm` 是就地的小函式,我沒找到可重用的同功能輔助函式(只查了鄰近的技能檔測試,沒有全檔搜)。要注意的是 F2 的第二套放行規則,以及 F1 的兩套記法。

不對齊共 4 條,其中 major 1 條。

附註:本席只做讀取,沒跑測試,也沒建任何暫存目錄,所以沒有要刪的東西。派工詞提到的 `.warming` 鎖檔,我查時已不存在,沒動它。
