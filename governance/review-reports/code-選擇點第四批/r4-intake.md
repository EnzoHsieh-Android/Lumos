# code-選擇點第四批 r4 收貨紀錄(複看輪,使用者裁「甲」:再複看一次)

兩席:正確性-sonnet(只看第三輪那次修補,r4-repair.patch 307 行)、世界-sonnet(照使用者先前的裁定,超過三輪每輪加一席上網查規格與業界對照)。報告從逐字稿原樣存。
收貨:三條引句全錨定、已是正規格式、兩席都沒動 repo(reflog 沒有新動作)。refcheck 報 governance/residual-index.json 不存在:席位引它是說「沒有變動」,分支裡本來就沒有。seat-check 說兩份報告沒提修補差異檔名:引句都錨在那份檔裡,有讀。
正確性席自報中途兩支改壞腳本互相污染、還原後依序重跑;它的 F1 由編排者另外重做過(見下)。

## 重現

| 發現 | 來源 | 怎麼重現 | 結果 |
|---|---|---|---|
| f1 | 世界-sonnet F1 | 9311072f8、5a2fd246b 兩版 ret.yml 掃引數後帶「左括號結尾的行尾註解」的 listOf/HashSet/HashMap | HIT:修前三列都命中,修後三列都不命中 |
| f2 | 正確性-sonnet F1 | 複製品裡把 C-77 的排除改成 `{all: [{regex: '^null$'}, {inside: {kind: jump_expression}}]}` | HIT:席位附的修後 479 過;補了檢查與樣本後同一個改壞在形狀判準紅 2 條、樣本紅 1 條 |
| f3 | 正確性-sonnet F2 | 讀 `_cb3_rule_shape`:同一行有 `inside:` 就整行看 `stopBy: end` | HIT:`not: {has: {stopBy: end, kind: x, inside: {kind: z}}}` 會判成要包;現有規則檔沒有這種寫法 |

## 分組與去向

| 組 | 發現 | 一句 | 去向 | 種類 |
|---|---|---|---|---|
| J1 | f1(minor) | 「沒有引數」只看括號那段文字的結尾,註解也算在文字裡 | 折:改看語法樹,引數列裡沒有引數節點、也沒有尾端 lambda | code |
| J2 | f2(minor) | 「六列一字不差」把整行排除抹掉,C-72、C-73、C-77 的排除多塞條件看不到 | 折:整行抹掉只留給集合三列,其餘三列照舊只抹樣式字串;補 `= null` 不命中的樣本 | code |
| J3 | f3(minor) | 形狀判準在同一行「往下找到底、另有只看一層的 inside」時誤判成要包 | 放行:只會讓測試變紅、不會漏放,現有規則沒有這種寫法;要分清楚得在測試裡寫一個小括號解析器,不划算。真的寫出這種規則時測試當場會紅,那時再處理 | code |

## 歸因

三條都是第三輪修補造成,兩版結果在上表與席報告裡:f1 修前命中、修後不命中;f2 修前紅、修後綠;f3 修前判不用包、修後判要包。

## 出處清單(修前先列)

- J1:ret.yml 三份(C-74、C-75、C-76)、測試合成規則一處。四份規則檔裡其他比對括號文字的只有 api.yml 的 trim、distinct、sorted 三列,樣式開頭與結尾都錨住(`^\(\s*\)$`),括號裡有註解時不會命中,沒有這個問題。
- J2:測試一處。

## 保留案例

- 第三輪的樣本(有內容後接空括號、引數裡有呼叫、型別參數裡有括號)全部照舊。
- 兩個有命中的真實專案:回傳值六列的命中逐筆相同(C-72 11、C-73 7、C-74 21、C-77 35)。
- 順帶變好:`listOf(/* none */)` 原本被當成有內容、會多問一題,現在算空集合。

## 逐處改壞(最後一次改規則之後跑)

- 改到的三行加上同位置的其他列共 92 處:殺 84,活 8。第一次跑活 11,其中「拿掉引數列的種類限定」不是等價(`listOf<Int>(x)` 會被誤判成空集合),補三行樣本才殺掉。
- 活的 8 處:拿掉 `kind: call_suffix` 3 處(只有這種節點底下才有引數列,等價);改壞腳本替舊寫法準備的「多加一條括號結尾」3 處(每個呼叫都成立,沒作用);C-78、C-79 的 `\b` 2 處不是這次改的規則。
- 測試本身改壞 4 種(C-72、C-77 的排除加位置條件、C-75 單獨拿掉 lambda 那項、換回舊規則)各自紅。

## 先查世界

- PRIOR-ART: J1——世界席查的:ast-grep 的 regex 比對節點全文,子節點也算(https://ast-grep.github.io/reference/rule.html );tree-sitter-kotlin 把註解列在 extras,可以出現在括號裡(https://raw.githubusercontent.com/fwcd/tree-sitter-kotlin/main/grammar.js );Kotlin 規格的 callSuffix 是引數列或引數列加尾端 lambda(https://kotlinlang.org/spec/syntax-and-grammar.html )。採用:用節點種類認「引數列裡沒有引數」,同一份規則包的另一條規則本來就這樣寫。
- PIT 的等價過濾只認零引數的空集合工廠(https://raw.githubusercontent.com/hcoles/pitest/master/pitest-entry/src/main/java/org/pitest/mutationtest/build/intercept/equivalent/EquivalentReturnMutationFilter.java ),我們的名單比它寬,方向一致。
- PRIOR-ART: J2、J3——專案自己的測試判準,沒有查外部。
