severity: minor

## 1. 基準時刻守衛漏掉超大整數,finish 仍會拋 OverflowError
severity: minor
blocking: 否
引句:「if not isinstance(base, dict) or not isinstance(base.get("ts"), (int, float)) or not math.isfinite(base["ts"]):」
file: `scripts/lumos:48558`
歸因:有證據的原有漏查(修前、修後都會拋同一類例外,不是這次修補造成)
1. 輸入:基準檔的 `ts` 寫成 400 位數的 JSON 整數(例如 10**400)。`json.loads` 會讀成 Python 的大整數,`isinstance(..., (int, float))` 通過。
2. 修後走到 `math.isfinite(10**400)`,拋 `OverflowError: int too large to convert to float`。finish 整支崩掉,不是印「沒有基準,先跑 start」回 3。這跟 S2 D 想擋的是同一類壞檔,只是這一種漏了。
3. 修前版本(2d8ecdf)用同樣輸入,在 `age = now - base["ts"]` 就拋 OverflowError。
4. 查證:在副本的 S2 D 迴圈只放 `10**400` 跑 `-k deploy_observe_two_phase`。
   - 修前:`✗ ... EXCEPTION: int too large to convert to float`
   - 修後:`✗ ... EXCEPTION: int too large to convert to float`
5. 影響很小,因為基準檔只有人手改壞或寫壞才會出現這種值。守衛的意圖是「不是有限數字就當沒有基準」,改成 `isinstance(ts, float) and not isfinite`,或把 `isfinite` 包進 try,就能補上。S2 D 也沒覆蓋這一格。

## manifest 判定
- scripts/lumos:48138 的 `open(`(資源):誤報。我讀了該區的 `_dv_http_get`,這次改動沒有新增裸 `open()` 呼叫。`build_opener(...).open(...)` 放在 `with` 裡,例外路徑也會關閉。
- scripts/lumos:48156 的 `threading.`(併發):誤報。這個 repo 把併發類題目判為範圍外。而且背景執行緒只透過 `SimpleQueue` 交回結果,沒有共享的可變狀態。

## 圖譜鏡頭回答
- 部署後驗收.md(家):未破壞。這次改動只動 `_dv_http_get` 和 finish 讀基準那一行。節點記的兩條外部事實是子代理 session 與 Stop 鉤子輸出,跟這次改動無關。
- bound-tests-gate、guard-kill、lumos-cli-lifecycle、測試假綠形態、lumos-cli-read、design-loop 這 6 個 INVARIANT 節點:未破壞。這次沒動它們綁的程式或測試,只有 `scripts/lumos` 和 `scripts/test_lumos.py` 與它們共檔。
  - 測試假綠形態要求「還原翻紅釘要配前置斷言證明現場成立」。S10 M 的前置條件(`OpenerDirector.open` 被換成 `bye`)確實走到,我拿掉 `except BaseException` 實測會翻紅,所以符合。
- pitfalls-code-loop(RISK)和其餘只列名的節點:沒有可驗證的衝突。
- 殘留題:我跑了 `git diff 44174e385..11ae6394 --stat -- governance/residual-index.json`,輸出是空的,所以這條分支沒有改殘留索引。派工鉤子寫「算不出來」,這邊以我自己的核對為準。

## 三問回答
1. 原問題的修復效果有何行為證據?
   - S10 M:拿掉 `except BaseException` 後翻紅,輸出 `took=3.0 ('fail', None, '逾時(超過 3 秒還沒送完)')`,等滿上限才說逾時。保留時 1 秒內回 `SystemExit`。
   - S2 D:修前版本中 inf 會讓 `_dv_wait_left` 拋 OverflowError;我只用 inf 重跑修前版本,測試在這一步以 `cannot convert float infinity to integer` 紅掉。-inf 與 nan 的修前行為我沒有逐一單獨跑,標未判定。
   - S10 L 通過。我另外推演過把 `box.get(timeout=max(total, 0))` 改成 `timeout=1`,L 會紅,因為 1 秒小於 1.5 秒;這個變形沒有實跑。
2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?
   - `-k deploy_observe_http_total_deadline` 共 18 條全綠,耗時約 14 秒。`-k deploy_observe_two_phase` 共 6 條全綠。
   - 一般例外、底層逾時、轉址、代理、標頭慢送的路徑都照舊綠。
   - `except BaseException` 在背景執行緒裡不會吞掉本該往外傳的東西。執行緒裡的 SystemExit 本來就不會傳給主執行緒,KeyboardInterrupt 也不會送進非主執行緒。
   - `queue` 改成 `_queue` 別名是對的。同檔 `_dv_mgmt_get` 有叫 `queue` 的參數,會遮蔽模組名。
3. 新發現的同一案例在修前、修後各是什麼結果?
   - 只有 finding 1。修前、修後都是 OverflowError,屬原有漏查,不是修補回歸。

## 其他觀察(不列為 finding)
- 修補刪掉 r2 那支 patch `Thread.join` 的舊測試。如果把實作改回「`join` 後 `is_alive` 再 `get_nowait`」,18 條仍全綠(實測)。這個變形在功能上等價,沒有可重現的錯誤行為,所以不報。
- S10 L 的 `1.4 <= took < 3` 夠緊,抓得到逾時變短。

清理:`/tmp/lumos-seat-work/code-部署後驗收第二批/通才-sonnet` 已刪。我在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 下留的兩個紅燈現場(`gctl-run-c3m6dlm8`、`gctl-run-h2ajkmz8`)也已刪。我的其他幾次紅燈跑(拿掉 `except BaseException` 的實驗等)可能還留有未記下名稱的 `gctl-run-*` 現場。我不用萬用字元整批刪,所以沒清,留給編排者處理。另外我多下了一行對不存在路徑的 `rm -rf`,無作用。

總結:最高等級 minor
