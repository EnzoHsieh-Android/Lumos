# 第 1 輪收貨(2026-12-28)

九席都交回才寫進來。引句全部對得上凍結快照;資安席是乾淨輪,沒有引句。引用檢查列的不存在檔只有 `governance/residual-index.json`,是席位說明「這份檔沒有」時提到的。

依根因分成七組(同一條好幾席報的寫在一起):

| 組 | 根因 | 發現 |
|---|---|---|
| A | 併列與算編號各用一份內容 | 正確性-F1 邊界-F1 通才-F1 邏輯-F1 測試-F7 |
| B | 題數沒把整列成題的算進去 | 邏輯-F2 |
| C | 舊計劃的輸出跟以前不同 | 邏輯-F3 |
| D | 人回答時問的是什麼沒留下來,或說明講錯 | 通才-F2 通才-F3 正確性-F2 通才-F4 整合-F3 |
| E | 說明過期、範例自己就不合格 | 整合-F1 整合-F2 整合-F4 整合-F5 邊界-F3 |
| F | 改壞了測試照綠 | 測試-F1 測試-F2 測試-F3 測試-F4 測試-F5 測試-F6 測試-F8 測試-F9 測試-F10 |
| G | 怪輸入變慢、帳太長、訊息少講一種 | 資源-F1 資源-F2 資源-F3 資源-F4 邊界-F2 架構對齊-F1 架構對齊-F2 |

## 自己重現

先寫測試、在修之前的版本(5038c27a2)上跑 `python3.14 scripts/test_lumos.py -k expsrc`:222 過、27 紅;修完 258 過。

| 發現 | 輸入 | 結果 |
|---|---|---|
| 正確性-F1 邊界-F1 通才-F1 邏輯-F1 | 兩列只差空白 | HIT:KeyError 'said' |
| 邏輯-F2 | 只有整列成題的題 | HIT:印 0 題 |
| 邏輯-F3 | 忘寫標頭、「誰」那格有取代、標題在註解裡、選中的選項有值 | HIT:四處都跟改動前的程式不同 |
| 通才-F2 | 手寫的回答只有「照建議做」、沒附當時問什麼 | HIT:標成引句存在 |
| 通才-F3 | 代號回答之後改掉那一列 | HIT:只剩另外寫的問法,整列不見 |
| 正確性-F2 通才-F4 | 併題裡的待問列 | HIT:教人加 --as-is |
| 整合-F3 | 讀說明文字 | HIT |
| 整合-F1 | 手冊範例照抄 | HIT:AI 定那一列被說看不懂 |
| 整合-F2 整合-F4 整合-F5 邊界-F3 | 逐句開檔看 | HIT |
| 測試-F1 測試-F2 測試-F3 測試-F4 測試-F5 測試-F6 測試-F9 | 照席位的改法各改壞一次 | HIT:原本照綠,補測試後各自變紅 |
| 測試-F7 測試-F8 測試-F10 | 讀測試檔 | HIT:沒有對應案例 |
| 資源-F1 資源-F2 | 四萬個空白的一行;五百列引同一筆二十萬字的原話 | HIT:14.5 秒、3.3 秒;修完都在 1.5 秒內 |
| 資源-F3 | 三百列寫錯 | HIT:一筆帳 11527 位元組 |
| 資源-F4 | 原話超過一份的上限、三十列 | HIT:一批一列 |
| 邊界-F2 | 兩筆原話用頓號、逗號、空格、「和」隔開;格尾多句號 | HIT:說引句不在 |
| 架構對齊-F1 | 搜尋前綴 | HIT:同一支檔有另一組同前綴;沒有同名 |
| 架構對齊-F2 | 清單編號不存在 | HIT:訊息沒提 rows |

## 同一個問題還有哪幾處(先列再修)

- A:`_es_view` 的列、`_es_left` 的點、`_er_check` 的收件、`_es_print_lists`。點那一組本來就用同一份內容,只補測試。
- B:規格閘有兩句印題數(算得出來、算不出測試值),兩句都改。
- C:拿改動前的主程式(580051e80)逐一跑出預期,不從現在的程式算;報告、規格閘、spec-trace 三個出口都查過。
- D:記回答有四條路(重述、來源欄的列、決定、寫死的值)乘兩種記法(--answer、--asked)。沒留東西的是寫死的值那一條,留錯的是來源欄的列用 --asked 那一條。
- G:逐列重算原話的地方有三處(指紋、是不是同意、被取代的值),三處都改成一筆只算一次。

## 先查世界

- A PRIOR-ART: 算雜湊前先轉成同一種寫法,比對與雜湊用同一份內容。ash-core 先把字串做字元正規化再算。採用:併列直接用算編號的那一份。https://docs.rs/crate/ash-core/2.3.1/source/src/ash_core/canonicalize.rs
- B PRIOR-ART: 沒有另外查。這是一個數字少加一項,改成跟列題同一支函式算,沒有做法可選。
- C PRIOR-ART: 改舊程式先把舊輸出錄下來當標準答案,再拿新程式比(characterization test)。採用;它只保證沒變,不保證原本就對。https://en.wikipedia.org/wiki/Characterization_test https://www.freecodecamp.org/news/characterization-tests-before-refactoring-legacy-code/
- D PRIOR-ART: 英國個資機關要求同意紀錄留下誰、何時、當時被告知什麼、用哪一版。採用:當時的整列與問法都留。https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/consent/how-should-we-obtain-record-and-manage-consent
- E PRIOR-ART: Rust 與 Python 都把文件裡的範例當測試跑,範例過期就紅。採用:測試把手冊範例照抄進計劃。https://doc.rust-lang.org/rustdoc/write-documentation/documentation-tests.html https://docs.python.org/3/library/doctest.html
- F PRIOR-ART: 改壞一個運算元而沒有測試變紅,就是測試缺口。採用:每個席位點到的改法都進逐道改壞的清單。https://pitest.org/quickstart/mutators
- G PRIOR-ART: 沿用自己的:帳太長叫既有的 `_gate_event_fit`,清單清理叫既有的 `_choice_layer_prune`。

這七組都是第一次出現(設計審那三組是放行、讀表、回答追蹤;D 組碰到回答追蹤,但這次是少記一行,不是判斷錯)。

## 處置

全部折入,除了一條:

| 發現 | 處置 |
|---|---|
| 架構對齊-F1 | 放行:沒有同名函式,重複定義由既有的 lint 抓;現在整組改名會讓下一輪看不出這次修了什麼 |
| 其他 | 折 |

機檢:test-gap 測試-sonnet#F1,測試-sonnet#F2,測試-sonnet#F3,測試-sonnet#F4,測試-sonnet#F5,測試-sonnet#F6,測試-sonnet#F9
機檢:compat-legacy 邏輯-sonnet#F3
機檢:stale-text 整合-sonnet#F1
