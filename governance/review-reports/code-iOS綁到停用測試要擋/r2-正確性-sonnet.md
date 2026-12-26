severity: minor

## F1 計劃〈做法〉認 XCTest 行那一條還只寫 Mac 的印法
severity: minor
blocking: 否(只是文件沒跟上程式,程式行為正確)
引句:「1. XCTest:`Test Case '-[…類別 <名字>]' passed|skipped|failed (`。」
依據: repro: grep -n "Linux\|-\[…類別" docs/lumos-toolchain-knowledge/Projects/iOS綁到停用測試要擋_計劃.md

```
98:  1. XCTest:`Test Case '-[…類別 <名字>]' passed|skipped|failed (`。
100:  3. XCTest 預期失敗:`Expected failure in -[…類別 <名字>]:`。
189:| S1 | 綁 `testSkip`;`Test Case 'PayX.testSkip' skipped (0.001 seconds)` 加「Executed 1 test」 | …
240:| Linux 的 XCTest 行 | 印「類別.方法」,沒有 `-[…]` | …PrintObserver.swift |
```
- 問題:修補在預期值表、依據表、驗收段都加了 Linux,唯獨第 98 行這條認行規則沒加。照這條讀,會以為只認 `-[…]`。
- 改法:第 98 行補一句「Linux 印 `Test Case '類別.方法' …`」。第 100 行不用改,我在 corelibs 的 `XCTestCase.swift` 沒查到預期失敗的印法。
- 來源:修補造成(漏改)。

## F2 同名多模組一紅、一個看不到結果時,整段說明被認成看不到
severity: minor
blocking: 否(與這次修補無關;情境很窄,只影響推送閘記不記漏網,照樣會擋)
引句:「return "unseen" if d.count(_SWIFT_LINES_TAG) == d.count(_SWIFT_LINES_UNSEEN) else "seen"」
依據: repro: python3.14 -I probe2.py(把一紅、一「看不到」兩列餵給 `_bt_multi_detail`,再交給 `_swift_lines_kind`)

```
'unseen'
同名測試在 2 個表內的模組,各用自己的指令跑、取最差:模組 A(檔 T.swift)紅——rc=1;模組 B(檔 T.swift)證不出——逐支結果:看不到綁的那支,x
```
- **與這次修補無關**,修補前就是這個判法。
- ⚠ 我只驗到分類函式回 `unseen`,沒有端到端跑推送閘。
- 照程式讀:紅列的原因若帶著這段合成說明,推送閘那行 `_swift_lines_kind(why) != "unseen"` 會讓它不記漏網。
- 改法:合成判定是紅時,不套 `unseen` 的排除。

## 上一輪 4 項
1. **Linux 的 XCTest 行:修好了。**
   - 對過 `PrintObserver.swift`:結果行是 `Test Case '\(name)' passed|skipped|failed (N seconds)`,`name` 是 `類別.方法`,跟新樣式一致。
   - started 行、失敗訊息行、跳過訊息行都不會被當成結果行。
   - 新舊版對照:Linux 的跳過、黏行跳過、同名一過一跳,舊版全部放行,新版判證不出;通過與帶色碼的通過仍放行。
   - Mac 樣本兩版結果相同。第二個分支要求引號內沒有空白,Mac 的 `-[模組.類別 方法]` 不會走到它。
   - 長輸出(約 200–300 萬字的四種刁鑽樣本),新舊版都在 0.3 秒內。
   - 沒有在 Linux 實跑,計劃裡也照實寫了。
2. **正規式字元的跳脫:修好了。** 拿掉 `re.escape`,`t_swift_bound_skipped_unproven` 翻紅。
3. **被截掉的停用模組:修好了。**
   - 拿掉新的次要排序鍵會紅;把次要鍵排到判定前面也會紅。
   - C# 與其他語言的說明不以 Swift 標記開頭,次要鍵對它們是同一個值,排序是穩定的,順序不變(這點是讀程式判斷)。
4. **文件:做到了,只漏 F1 那一行。** 參考檔的三種看不到跟 `_swift_lines_why` 的判法對得上。切名字的註解已寫明同 `_xct_method`。

## 改壞測試與子集
- `-k t_swift_bound`:123 passed,0 failed。
- 六種改壞全部翻紅:
  - 別支樣式拿掉 Linux 分支
  - 綁定樣式拿掉 Linux 分支
  - Linux 分支拿掉那個點
  - 拿掉跳脫
  - 拿掉次要排序鍵
  - 次要鍵排到判定前面

實驗目錄 `/tmp/lumos-seat-work/code-iOS綁到停用測試要擋/正確性-sonnet` 已刪。

總結:最嚴重 minor,blocking 0 條。
