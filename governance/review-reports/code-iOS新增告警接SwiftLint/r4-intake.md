# 代碼審 r4 收貨紀錄(2026-12-22,使用者裁加開的一輪)

三位全新審查員(正確性、架構對齊、世界鏡頭,都是 sonnet),只看 r3 的修補。j1 到 j4 對正確性席 F1 到 F4,b1 對架構對齊席 A1,n1 對世界席 W1。
正確性席自陳:派工鏡頭逾時,沒收到固定席筆記與角色卡,那兩項這輪等於沒審。

## 重現

| 編號 | 怎麼試 | 結果 |
|---|---|---|
| j1 | 讀斷言:只查第 3 步有沒有「引用別份設定」字樣;修後在複本把判準方向寫反、拿掉一列、建議退回只加 try! | HIT;修後三種改壞都紅 |
| j2 | 讀斷言:只查範例檔名在不在;修後在複本把說法寫反 | HIT;修後紅 |
| j3 | 讀斷言:要求整節恰好一個 json 區塊;修後在複本多加一段無關的 json | HIT;修後照綠 |
| j4 | 讀健檢印的三步 | HIT,沒講設定檔要先提交;修後在複本拿掉那一句會紅 |
| b1 | 讀 _swift_lint_advice 與 _kt_lint_advice | HIT,步驟編號不在指路常數裡 |
| n1 | 自造 repo,parent_config 寫本機伺服器的網址、那一份打開 force_unwrapping,改動加一個強制解包;伺服器開著與關掉各跑一次 | HIT:開著時直接跑與閘都報;關掉後直接跑用快取照報,閘 clean、結束碼 0 |

## 先查世界

- j1、j2、j3(字面比對守不住文件,第四輪同一組根因)
  PRIOR-ART: Python 的 doctest 把文件裡的例子真的執行、比對寫在文件裡的結果(https://docs.python.org/3/library/doctest.html ,只看到搜尋摘要);採用同一個想法:文件的判準改成一張比對表、測試解析表的內容,表上兩個方向另由真的 SwiftLint 跑一次。不引入工具(零依賴)。
  方向:要換 — 從「查散文裡有沒有某句話」換成「解析表格加真跑」。來源 https://docs.python.org/3/library/doctest.html 、https://realpython.com/python-doctest/ 。這只換測試的寫法,不動閘。
- n1(引用的設定閘讀不到,第四輪同一組根因)
  PRIOR-ART: SwiftLint 抓過的網址設定快取在專案的 .swiftlint/RemoteConfigCache、會寫進 .gitignore,逾時預設 2 秒(原始碼 https://raw.githubusercontent.com/realm/SwiftLint/0.65.1/Source/SwiftLintFramework/Configuration/Configuration%2BRemote.swift ,世界席讀的;說明文件寫沒有快取時會失敗,跟 0.65.1 實測不符)。ESLint 找不到引用的設定會報錯。
  方向:對 — 仍不在閘裡解讀 SwiftLint 設定檔,寫明會漏並建議提交進 repo。來源 https://github.com/realm/SwiftLint 、https://eslint.org/docs/head/use/troubleshooting/couldnt-find-the-config 。
- j4、b1:改文字,沒有做法要查。

## 修補因果

j1、j2、j3、b1 是 r3 修補新寫的判準、斷言或文字(讀兩版固定的文字比對);j4、n1 在 r3 修補前就有。

## 處置

六條全部折入。這批修補動到文件、建議文字與測試,閘與判斷的程式沒有改;沒有再派新審查員看。
