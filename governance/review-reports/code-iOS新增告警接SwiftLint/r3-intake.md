# 代碼審 r3 收貨紀錄(2026-12-22,上限內最後一輪)

兩位全新審查員(正確性、架構對齊,都是 sonnet),看 r2 的修補。h1 到 h7 對正確性席 F1 到 F7,k1 對架構對齊席 A1。

## 重現

| 編號 | 怎麼試 | 結果 |
|---|---|---|
| h1 | 讀斷言的比對範圍:整節都算,後面〈SwiftLint 設定檔要注意〉也有同樣字樣 | HIT;收窄成只看第 3 步後,拿掉那一點會紅。r2 我自己改壞時用的樣式把兩處一起刪了,所以沒發現 |
| h2 | 在 AppTests/FooTests.swift 與 Tests/T.swift 各加強制 try 跑閘 | HIT,前者擋下、後者 clean |
| h3 | 已有只宣告 py 的 lint.json、整專案宣告檔名打錯 | HIT,狀態 no-files |
| h4 | 設定檔停用 force_try 後照第 3 步做 | HIT,狀態 clean |
| h5 | 共用設定只停用 force_try、放在 repo 外 | HIT,直接跑不報、閘擋下 |
| h6 | parent_config 寫 repo 外的絕對路徑 | HIT,閘讀得到;換一台會漏是推論,沒有第二台機器可試 |
| h7 | 讀斷言 | HIT(採信席的輸出) |
| k1 | 對照同類問題單的 about_code | HIT |

## 先查世界

- h1、h7(測試比對範圍與鬆緊)
  PRIOR-ART: 可執行文件一類的工具把文件裡的片段真的拿去跑、比結果(validoc https://pypi.org/project/validoc/ 、Doc Detective https://github.com/doc-detective/doc-detective );採用同一個想法的最小版:文件教的設定片段拿真的讀設定函式解析、文件講的測試位置拿真的判斷式核對。不引入那些工具(本專案零依賴)。
- h2(測試位置)
  PRIOR-ART: Apple 文件寫 Xcode 建的測試目標名字以 Tests、UITests 結尾(https://developer.apple.com/documentation/xcode/adding-tests-to-your-xcode-project);C# 技能文件對 Shop.Tests/ 已經寫明不在內、偏嚴不漏。沿用:照實寫,不改閘。
- h4、h5、h6(引用的設定,第三輪同一組根因)
  PRIOR-ART: 同 r2-intake.md(ESLint 找不到引用的設定會報錯、SwiftLint 只印一行)。
  方向:對 — 仍然不在閘裡解讀 SwiftLint 設定檔;驗法從「加一種寫法」換成一個判準:閘的結果要跟直接跑一致,打開與停用兩個方向都涵蓋。來源 https://eslint.org/docs/head/use/troubleshooting/couldnt-find-the-config 、https://github.com/realm/SwiftLint 。
- h3、k1:改文字與欄位,沒有做法要查。

## 修補因果

h1、h2、h5、h7 是 r2 修補新寫的文字或斷言造成的;h3、h4、h6 修前就有;k1 是 r2 新開的問題單。

## 處置

八條全部折入。到上限;這輪的修補沒有新審查員看過,要不要再開一輪交使用者決定,所以沒有留代碼審通過的紀錄。
