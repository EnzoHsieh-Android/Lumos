# 代碼審 r3(第二次複看)收貨紀錄

- 上一輪修正檢查:`lumos loop fix-check code-iOS改動選擇點 --round r2` 全部通過(255.2 秒)。

## 重現

| id | 席位 | 命令或查證 | 輸出 | 判定 |
|---|---|---|---|---|
| e1 | 正確性 F1 | 把席位的輸入交給 `_choice_file_points`,原文與刪後各跑 `swiftc -typecheck` | 條件跨行、指令行尾的多行註解:原文 0、刪後 1(reference to member 'b' cannot be resolved);巢狀註解要後面有 `#if` 才成立 | HIT |
| e2 | 正確性 F2 | 同上,巢狀註解裡有點 | 沒有壞法(漏挑) | HIT |

歸因:e1 前兩種、e2 是有證據的修復回歸(修前 7e3ebe4f 不產出、修後 d14f48a2 產出;e2 相反);條件跨行又只接屬性的那種兩版都刪,是原有漏查。

## 根因分組與折法

- 鏈接在 `#if` 裡(e1,跟 r1 的 b1、r2 的 d1 同一族,連三輪):不再認是不是鏈。一句後面跳過空白與註解,緊接 `#if` 就不刪,不讀條件與內容。
- 代價實測:四批開源語料 583365 句可刪的呼叫,後面緊接 `#if` 的 295 句,其中獨立的一句 273 句跟著放掉;「後面直接是點」0 句,那段寫法刪掉。
- e2 放行:註解裡還有註解時不配對、直接不刪,漏挑一個壞法、不會產出錯的壞法;同一批語料只出現 1 句。

## 先查世界

- e1 `PRIOR-ART:` Swift 語法書寫明多行註解可以巢狀(Nesting multiline comments is allowed),一條正規表達式配不準(https://github.com/swiftlang/swift-book/blob/main/TSPL.docc/ReferenceManual/LexicalStructure.md );SE-0308 允許鏈接在 `#if` 裡、可巢狀(https://forums.swift.org/t/accepted-se-0308-postfix-if-config-expressions/47780 )。Muter 的說明只講測試建置排除掉的 `#if` 區塊不變異、編不過的變異很常見,沒提到鏈(https://github.com/muter-mutation-testing/muter )。採用:放掉這種句子。排除:自己寫小掃描器配括號與巢狀註解(要跟編譯器的剖析器對齊,換來的只有萬分之五的句子)。
- 方向:要換 — 從「認出鏈才不刪」換成「緊接 `#if` 就不刪」(來源就是上面前兩個網址)。

## 修後自查

- 樣式逐處改壞 9 處,全部殺掉;先前的案例擠在同一份檔裡會互相干擾(條件跨行的兩案修前不紅),改成一案一檔後修前 5 案紅。
