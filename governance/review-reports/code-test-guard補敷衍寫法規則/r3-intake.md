# code-test-guard補敷衍寫法規則 代碼審 r3 收貨紀錄

兩席讀同一包 r3-pack.patch;從逐字稿存檔(架構對齊席第一版檔首 clean 卻有三段 `## A<編號>` 標 minor 的對照紀錄,請它照格式重交、內容結論不改,存的是重交那一版),quote-check 對 r3-pack.patch 全數錨定、refcheck 全對得上。共 2 條:C1(major)、C2(minor);架構對齊席 clean。

## 機械重現(編排者)

| id | 重現 | 結果 |
|---|---|---|
| C1 | `assertThat(r)  // 排序後` 換行 `.isEqualTo(1)`:`_tg_fn_findings` 回 `['tq/dangling-assert']` | HIT |
| C2 | `if (x) {` 換行 `assertThat(r)` 換行 `}`:`_tg_fn_findings` 回 `[]` | HIT |

refuted:無。

## 歸因

- C1:有證據的原有漏查——席位兩版(5545b356、cf21536a)同輸入結果相同。根因跟 r1 C6(行尾註解進 mock 的值)同一族:結構判讀一處看剝過註解的文字、一處看帶註解的原文。
- C2:有證據的原有漏查——兩版結果相同。

## 跑滿上限

standard 上限三輪,r3 仍有 major。先查方向(見下),攤給使用者;使用者 2026-12-02 裁「再開一輪 (Recommended)」。

## 處置(全折)

1. C1:四條新規則拆呼叫、取值改看剝掉註解、保留字串的原文(`_tg_strip(raw, keep_strings=True)`,位置同 mbody);`_tg_statements` 輸出照舊不動。補 `// 註解` 與 `/* */` 夾在中間不列、`assertThat(x) // same` 換行 `.isEqualTo(x)` 列比自己;改回看帶註解原文會翻紅。
2. C2:`if`/`for`/`while` 以 `{` 結尾時下一行算獨立成句;行尾 `?` 是可空型別、從續行字元拿掉(抓不到清單同步)。補兩個正例;各自改回會翻紅。

## 先查世界

- PRIOR-ART:斷言沒接判斷的判法——SonarJava S2970 看呼叫鏈的結構;PMD 的同類規則在鏈被存進變數時誤報,鏈層級判讀本來就有邊角。https://rules.sonarsource.com/java/tag/assertj/RSPEC-2970 ;https://github.com/pmd/pmd/issues/4765
  方向:對 — 兩個工具都在結構上判、不靠逐字;我們沒有語法樹(零依賴),修法是讓所有結構判讀看同一份剝過註解的文字,不換形狀。
