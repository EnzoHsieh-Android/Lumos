# 用正式程式重量(2026-12-25)

白話:計劃裡的數字原本是用原型量的。實作放進 `scripts/lumos` 之後,拿正式程式對同一批開源專案重跑一次,看有沒有走樣。

## 代碼審第一輪折入後再量一次

- 歷史:「斷言變弱」61 → 60,其他全部相同。少的是 Element X `884e5a1f2` 的一支:它其實多了兩句斷言,舊版把 `as?` 加冒號看成三元,才算成相等比對變少。
- 單版:「例外被接住」46 → 50,其他全部相同。多的四支都在 WooCommerce 的 `RemoteTests.swift`:斷言只寫在 `catch` 裡,前後的等待等的是通知,沒丟例外時那幾句不會跑。
- 測試計劃檔:相同。

下面是派審前那一版的數字。

## 怎麼量

- 歷史:四個專案(NetNewsWire、Pocket Casts、Home Assistant、Element X)主線最近 350 個提交,每個跟第一個父提交比;`.swift` 兩版各讀一次,走正式程式的判是不是測試檔、切函式、對齊名字、`_tg_test_rules`。
- 單版:21 個專案現在的每一支 `.swift`,當成新寫的檔判一次。
- 測試計劃檔:同一批專案抓得到的歷史,走 `_tg_plan_cands`。
- 量測腳本不放這裡(卷證目錄不放程式)。

數字是修掉「直接接大括號的斷言輔助函式」之後重量的:單版的「沒有斷言」從 1039 變 1005、「只檢查有值」從 1223 變 1218,歷史的「只檢查有值」從 43 變 42,其他一樣。

## 歷史提交

```
1400 個提交
{'提交': 479, '檔': 2055, 'tq/test-removed': 163, '有候選的提交': 156, 'tq/skip-added': 16, 'tq/no-assertion': 63, 'tq/assert-weakened': 61, 'tq/expected-changed': 126, 'tq/data-row-removed': 14, 'tq/presence-only': 42, 'tq/catch-no-fail': 2, 'tq/conditional-assert': 7, 'tq/timeout-raised': 9}
sw-corpus/netnewswire {'提交': 48, '檔': 82, 'tq/test-removed': 11, '有候選的提交': 15, 'tq/skip-added': 1, 'tq/no-assertion': 5, 'tq/assert-weakened': 14, 'tq/expected-changed': 2}
sw-corpus/pocketcasts {'提交': 72, '檔': 106, 'tq/test-removed': 9, '有候選的提交': 9, 'tq/skip-added': 2, 'tq/expected-changed': 5, 'tq/assert-weakened': 1}
sw-corpus2/homeassistant {'提交': 206, '檔': 1483, 'tq/test-removed': 82, 'tq/data-row-removed': 11, '有候選的提交': 79, 'tq/expected-changed': 106, 'tq/assert-weakened': 31, 'tq/presence-only': 38, 'tq/skip-added': 11, 'tq/no-assertion': 55, 'tq/catch-no-fail': 2, 'tq/conditional-assert': 7, 'tq/timeout-raised': 9}
sw-corpus/elementx {'提交': 153, '檔': 384, 'tq/test-removed': 61, 'tq/assert-weakened': 15, '有候選的提交': 53, 'tq/expected-changed': 13, 'tq/no-assertion': 3, 'tq/skip-added': 2, 'tq/data-row-removed': 3, 'tq/presence-only': 4}
```

跟原型(第一輪審查折入後)比:

| 規則 | 原型 | 正式程式 | 為什麼不同 |
|---|---|---|---|
| 有候選的提交 | 156 | 156 | 相同 |
| 快照門檻 | 6 | 0 | 第二輪收窄:只列既有測試放寬的;那 6 筆是新寫的測試或不是快照的呼叫 |
| 其餘九條 | 163/126/63/61/16/14/9/7/2 | 相同 | 相同(測試不見、預期值、沒斷言、斷言變弱、跳過、資料列、逾時、條件裡、例外被接住) |
| 不會執行 | 0 | 0 | 中途一版冒出 30 筆誤報(整支檔搬到 Swift Testing),已修,這次重量為 0 |

## 單版

```
305770 斷言
116906 測試
27235 @Test字樣
27235 @Test切到
11571 檔
1218 tq/presence-only
1005 tq/no-assertion
570 HIT tq/skip-added 跳過:XCTSkip
278 HIT tq/skip-added 跳過:return
203 tq/not-run
173 HIT tq/skip-added 跳過:XCTSkipUnless
105 HIT tq/skip-added 跳過:XCTSkipIf
70 tq/self-compare
51 tq/conditional-assert
46 tq/catch-no-fail
23 HIT tq/skip-added 跳過:XCTExpectFailure
14 HIT tq/skip-added 跳過:.disabled
11 HIT tq/skip-added 跳過:.enabled
2 HIT tq/skip-added 跳過:withKnownIssue
===== tq/no-assertion 1005
===== tq/presence-only 1218
===== Htq/skip-added 1146
===== tq/conditional-assert 51
===== tq/not-run 203
===== tq/catch-no-fail 46
===== tq/self-compare 70
```

「不會執行」219 → 203、「自己比自己」87 → 70:少掉的逐條看過,都是正常寫法(第二、三輪收緊判法)。

## 測試計劃檔

- 改到測試計劃檔的修改 11 次,列 1 次。原型列 2 次,逐筆對照:
  - NetNewsWire `67f2c134b`:原本略過整個 `ScriptingTests`,改成只略過其中六支。測試是變多跑,原型誤報,正式程式不列。
  - Pocket Casts `ef62e85af`:三個模組測試的專案路徑從 `Modules/DataModel` 這類改成 `Modules`,名字沒變;同一次多略過一支 `testQueryPerformance`。正式程式第一版列成三筆「目標不見」、那支略過沒列。這是缺陷,已修成兩邊各剩一個同名目標就當同一個比,修後只列那支略過;測試先紅後綠。
