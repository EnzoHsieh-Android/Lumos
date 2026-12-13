severity: minor

## 發現

### 1. 讀取執行緒被非 Exception 例外殺掉時,從立刻回報變成等滿整段上限再說逾時
severity: minor
blocking: 否
引句:「# 結果從佇列拿、等到點就算逾時:不用「等完再看執行緒還在不在」——結果可能剛好在兩次檢查之間交回而被丟掉」
file: `scripts/lumos:48161`
歸因:有證據的修復回歸(兩版都實跑過)

1. 修補刪掉了 `th.is_alive()` 之後的 `return "fail", None, "讀取執行緒沒有交回結果"`。這條路守的是「背景執行緒死了、一個結果都沒交」。
2. `work()` 只接 `except Exception`。像 `SystemExit` 這類 `BaseException` 會讓執行緒靜默結束,佇列裡沒有東西。新碼的 `box.get(timeout=total)` 只能乾等到時間到。
3. 重現:把 `urllib.request.OpenerDirector.open` 換成 `raise SystemExit(1)`,再呼叫 `_dv_http_get(url, {}, 3, 100, False)`。
   - 修前(b520d6d):`('fail', None, '讀取執行緒沒有交回結果')`,耗時 0.01 秒。
   - 修後(2d8ecdf):`('fail', None, '逾時(超過 3 秒還沒送完)')`,耗時 3.01 秒。
4. 計劃書 `部署後驗收第二批_計劃.md` 第 150 行仍寫「主執行緒分得出『等到了結果』『執行緒自己出錯結束』『等不到』三種」。這句對 `BaseException` 已經不成立。
5. 實際風險低:只有在單人使用、urllib 底層丟出 `BaseException` 的極少數情況才會碰到。
6. 沒有任何測試覆蓋這條路。我用 `-k http_total_deadline` 實測,修前與修後的測試都綠(修後 17 條全過,新增的 S10 L 只擋 `join`/`is_alive` 舊機制)。
7. 兩種處理都可以:在 `work()` 加 `except BaseException` 的兜底並 `put` 結果,或在計劃書裡把「三種」改成現況。

## manifest 判定

- claim 1:`scripts/lumos:48138`,`open(` 檔案 handle。誤報。該處是 `with urllib.request.build_opener(...).open(req, ...) as resp:`,由 `with` 關閉。行號與 HEAD 差一行,該行本身是 `parts, size = [], 0`。
- claim 2:`scripts/lumos:48156`,threading 共享狀態。判誤報。這屬併發類,在這個 repo 範圍外。結果走 `queue.SimpleQueue`,本身就是執行緒安全的。該行號在 HEAD 是 `isinstance(e, TimeoutError)` 那行,並不含 threading。

## 圖譜鏡頭

- `Systems/部署後驗收.md`(家):未破壞。diff 不碰 hook 與收工輸出。計劃書的 S10、S11 與預期值表已改成現況,唯一例外是上面第 1 條的「三種」那句。
- `bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`pitfalls-code-loop`、`design-loop` 這幾個固定席:未破壞。diff 只動 `_dv_http_get`、`cmd_deploy_verify` 的一行訊息,以及 `test_lumos.py` 的 `deploy_observe` 測試。
  - 沒有改 gate、guard、reinject、reader 的程式路徑。
  - 沒有改任何帶 `[test:]` 的合約行所綁的測試。
- 超出上限、只列名的那批節點:沒有逐篇讀。從 diff 範圍看與這次改動無關。
- 「這次新增的殘留」:`git diff 44174e385..2d8ecdf2a --stat -- governance/residual-index.json` 輸出為空,沒有新增殘留。

## 三問

1. **原問題的修復效果有何行為證據?**
   - G1「還要等 0 秒」:我把 `_dv_wait_left` 改成 `int(limit-elapsed+0.999)` 再跑 `two_phase`,S2 C 翻紅,輸出「還要等 0 秒」。
   - G2 結果在到點後才交回:把 `scripts/lumos` 回到修前版本、保留新測試,S10 L 翻紅,得到「讀取執行緒沒有交回結果」。
   - G3 `S6 ⑯⑰⑱`:分別拿掉 `AADSTS`、`ResourceGroupNotFound`、`Forbidden`,三次都各自只翻紅對應的那一案。
   - G4 權杖失敗只試一次:改成 `if not tok.get('v')` 即不快取失敗,S7 D 新斷言翻紅。把快取整個拿掉,S7 D 舊斷言也翻紅。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
   - `-k deploy_observe` 共 215 條通過、0 條失敗。
   - `box.get(timeout=total+30)` 讓 S10 A 翻紅,耗時 18.8 秒。
   - 把逾時分支改回舊字串,S10 A、B、G 翻紅。
   - 例外類別名與逾時分類這條路(S10 K)沒有退步。
   - 唯一退步是第 1 條。
3. **新發現的同一案例在修前、修後各是什麼結果?**
   - 第 1 條:修前 0.01 秒、說「沒有交回結果」;修後 3.01 秒、說「逾時」。
   - 我沒有另外發現測試輔助(`_DvLab`、全域替換 `Thread.join` 與 `is_alive`)的洩漏。S10 L 在 `finally` 還原。`ThreadingHTTPServer` 是 daemon 執行緒,不會在被替換的 `is_alive` 上卡住。
   - S10 L 對修後程式是空轉:新碼不再呼叫 `join` 或 `is_alive`,測試只擋舊機制回頭。這不是缺陷,只是它擋不到「新佇列等待本身的競態」。

總結:最高等級 minor
