severity: major

## F1 條款 S2 說不帶大括號的 `continue`、`return@標籤` 會換成 `Unit`,沒有任何測試驗到

severity: major
blocking: 是
引句:「("HIT", "C-79", "if (y > 10) break"), ("HIT", "C-79", "if (n > 100) return 100"), ("HIT", "C-79", "if (n > 100) return null"),」
file: `scripts/lumos_tests/test_choice_batch4.py:293`
依據: repro: `grep -n '// HIT.*C-79' configs/ast-grep/kotlin-choice/samples/choice-batch4.kt`,再把 C-79 規則複本加一行 `- not: {regex: '^(continue|return@\w+)$'}` 後跑 `choice_sample_problems`

```
85:    for (y in xs) { count++; if (y > 10) break } // HIT C-79
87:    for (y in xs) { count++; if (y > 9) return } // HIT C-79
89:    if (c) return // HIT C-79
128:    if (n > 100) return 100 // HIT C-79 C-73
135:    if (n > 100) return null // HIT C-79

改壞後的 C-79(在臨時目錄的複本上):
probs [] sample problems with mutated C-79: []

對 `if (x > 0) continue; log()` 與 `if (it == 1) return@forEach; log()` 掃描:
正版規則:  C-79 2 continue / C-79 3 return@forEach
改壞規則:  (沒有任何 C-79 命中)
```

1. 真規則樣本的 C-79 命中只有 `break` 與 `return` 兩種(帶值、不帶值)。
2. `t_choice_points_batch4_jump` 用的是測試自寫的合成規則,它的不帶大括號正例也只有 `break`、`return`、`return 值`。
3. 所以把真規則改成完全不挑 `continue` 與 `return@標籤`,樣本核對照樣零問題。S7、S9、S10 依讀碼判斷也碰不到這兩種(這三支我沒實跑)。
4. 現行規則行為是對的,缺的是守它的測試。要在樣本各補一行 HIT,並在 `_CB4_S5_MARKS` 補上。

## F2 規格閘筆記的類別清單已過期,「另開分支更新」沒有分支,也沒有回頭條件

severity: minor
blocking: 否
引句:「Systems/規格閘 不是這次改動檔的家,每支檔有家會擋,那條 WHY 的類別清單另開只改筆記的分支更新」
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:139`
依據: file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:139`

1. 第 139 行仍寫「2 空值處理與刪掉陳述(NUL、SBR)」,程式的第 2 級已含 `RET`。
2. 計劃範圍 6 說另開分支更新。`git branch -a` 裡看不到這樣的分支。計劃的兩行 `REVISIT:` 都是 2027-03-31 的上線數字回顧,沒有這件事。
3. 後果是這句舊清單沒有東西提醒人回頭改。
4. 這次 diff 本身就改了規格閘的 `verified_by`,計劃的 `lands_in` 也列了它。
5. 補一行帶日期的 `REVISIT:` 即可,或直接在本分支改那一句。

## F3 S8 的「每提交不超過 10 秒」只在可比條件下量了每專案 2 個提交

severity: minor
blocking: 否
引句:「耗時量的是每個專案改動行數最多的兩個提交(甲 71a0c1b、ab4df1f,乙 c1f6e3a、c49ba60),一次跑一個,當時機器負載約 20」
file: `docs/lumos-toolchain-knowledge/Verification/2026-12-25_選擇點第四批上線前實測.md:38`
依據: rule:Projects/選擇點表第四批常用語法_計劃#S8

1. 表格列名是「每個提交耗時(最慢)」,實際只有 20 個提交中的 4 個在負載約 20 時量過。
2. 全部 20 個提交唯一那次量測超過門檻(12 到 13 秒,負載超過 100)。
3. 「改動行數最多的兩個就是最慢的」是沒寫出來的假設。其餘 16 個在正常負載下沒量到。
4. 筆記有揭露量法,但 `status: pass` 與表格容易讓人讀成 20 個都量過且通過。應在表格列名或〈天花板〉寫明。

## 已核對、沒找到問題的部分

- **預期值表實跑**:用正式型錄與規則跑了 25 例,C-72 到 C-91 每列至少一例,換出的新行都與預期一致。包含 `for (i in (0..n) step 2)` 自動加括號、`!in 1..3`、distinct 與 sorted 各拿掉一段。
- **條款綁定**:第四批條款綁的測試名都在新分檔裡;S8、S11 是人工條款。既有行為那份的 8 支測試都在 `test_keeps_existing.py`。
- **數字**:型錄讀出 91 列,31+6+18+16+20=91;類別 8 種。S8 的百分比算得對。被挑次數與「新增加改挑」相符(甲 80=55+25,乙 59=38+21)。0 次的 8 列也對得上。
- **型錄與筆記**:Kotlin 型錄的列、說明、不收理由與規則檔一致;C# 型錄補的那句屬實。kotlin規則包對雙重否定形狀的分類與 `ret.yml`、`sbr.yml`、`ror.yml`、`api.yml` 一致。
- **RETIRE-IF**:引用的 `gov --stats` 輸出行(無效壞法、依列號、單一測試殺掉 3 支以上不同檔)在 `scripts/lumos` 裡都存在。
- **沒驗的**:S11 的實編與 S8 的真專案量測我無法重現。測試總檔依規定沒跑。

## 圖譜固定席逐條判定

- **kotlin規則包**(家):行為宣稱與 diff 一致,`about_code` 與 `verified_by` 已補,不破壞。
- **測試假綠形態**(★INVARIANT★):管的是修 bug 的還原翻紅釘要配前置斷言。這次是新功能測試,不觸發。F1 是另一種覆蓋缺口。
- **授權與歸屬**(★INVARIANT★):新測試分檔帶 SPDX 兩行,沒動授權檔白名單與主程式檔頭,不影響。
- **bound-tests-gate、canary-audit**(★INVARIANT★):沒改閘或記帳程式,帳本只是新增紀錄,不影響。
- **測試執行器、test-quality-handbook、arch-alignment-lens**:只新增一支分檔並改幾個釘值,它們描述的行為沒變。
- **只列名的其餘節點**:diff 沒改 `scripts/lumos`,不影響它們宣稱的指令行為。規格閘的過期句見 F2。

我的臨時目錄 `/tmp/lumos-seat-work/code-選擇點第四批/整合-sonnet` 已用指定指令刪掉。repo 內沒有改動,`git status` 只有本來就未追蹤的 `governance/review-reports/code-選擇點第四批/`。

最高等級:重大一條(F1),另有輕微兩條(F2、F3)。
