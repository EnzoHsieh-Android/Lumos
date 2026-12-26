# 第一輪收貨

兩席報告格式、引句、引用檢查全過;沒有席位動過 repo。

## 重現表

| 編號 | 席 | 內容 | 怎麼重現 | 結果 | 去向 |
|---|---|---|---|---|---|
| a1 | 正確性 | Linux 的 XCTest 行認不得:跳過的判綠、通過的可能誤擋 | 開 swift-corelibs-xctest 的 PrintObserver.swift:印 Test Case '類別.方法' skipped (…);照它組樣本,修補前判綠與誤擋各一 | HIT | 折 |
| a2 | 正確性 | 名稱的標點沒有測試守 | 把跳脫拿掉,新加的 price (tax) + 1 那列紅 | HIT | 折 |
| a3 | 正確性 | 同名超過列出上限時,被停用的那個被截掉、漏網沒記 | 用 _bt_multi_detail 組 7 項,停用的排最後:修補前說明裡看不到它 | HIT | 折 |
| a4 | 正確性 | 技能參考檔沒講三種看不到的 | 讀那一條,沒有例外 | HIT | 折 |
| a5 | 架構對齊 | 切完整名稱的規則另寫一份,跟計劃說的不一樣 | 讀 _swift_bound_res 與 _xct_method | HIT | 折 |

a5 採席位給的第二種改法:截斷留行只吃樣式,判定與留行要同一份,所以留樣式、在程式與計劃寫明規則同 _xct_method。

## 先查世界

- PRIOR-ART: a1 查 swift-corelibs-xctest 的 PrintObserver.swift(https://github.com/swiftlang/swift-corelibs-xctest/blob/main/Sources/XCTest/Private/PrintObserver.swift)與 xcbeautify 的 CaptureGroups.swift(https://github.com/cpisciotta/xcbeautify/blob/main/Sources/XcbeautifyLib/CaptureGroups.swift):後者替 Linux 另寫一種「類別.方法」樣式。採用同樣的兩種並收。沒有 Linux 可以實跑。
- PRIOR-ART: a2 Python 官方文件的 re.escape 就是給「把任意字串當字面比對」用的(https://docs.python.org/3/library/re.html#re.escape),程式本來就用了,只補測試。
- PRIOR-ART: a3 沿用這支函式既有的做法(超過上限時先列最差的),多一層排序,不加旁路。
- a4、a5 是文字,不查。

## 修補再改壞

修補處改壞 7 種(拿掉跳脫、Linux 綁的不認、少了類別後面的點、Linux 別支不認、排序不看類別、反過來、先看類別),全部有測試翻紅。
